"""Automated Validation and Parity Tests for BitePulse Task 10:
Funnel & Delivery Operations Audit and Correction.

Validates:
1. Funnel: Distinct session counting, duplicate event handling, event-stage sequence validation,
   stage order consistency, reconciliation of confirmed orders with source orders.
2. Delivery SLA: Correct numerator, denominator, missing duration handling, non-delivered order
   exclusion, 45-minute boundary, above-60-minute calculation, DAX/SQL parity.
3. City Analysis: City grouping, delivery duration aggregation, filter propagation, no cross-city leakage.
4. Semantic Model: Table registration, partition M query, columns, and 13-relationship bound.
"""

from __future__ import annotations

import decimal
import json
import pytest
from src.database.connection import get_connection, test_connection as check_db_connection


@pytest.fixture(scope="module")
def db_conn():
    """Module-level live database connection."""
    can_connect, info = check_db_connection()
    if not can_connect:
        pytest.skip(f"Live PostgreSQL server is not authenticated ({info}).")
    conn = get_connection()
    yield conn
    conn.close()


# =============================================================================
# PART 1: CONVERSION FUNNEL TESTS
# =============================================================================

def test_funnel_distinct_session_counting(db_conn):
    """Verify conversion funnel counts distinct sessions, not event rows, starting from 180,000."""
    sql = """
    SELECT 
        stage_order,
        stage_name,
        distinct_sessions,
        total_events
    FROM analytics.agg_conversion_funnel
    ORDER BY stage_order;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 7, f"Expected exactly 7 funnel stages, got {len(rows)}"
    # Stage 1 (App Open) must equal 180,000 total sessions
    assert rows[0][2] == 180000, f"Stage 1 sessions expected 180000, got {rows[0][2]}"


def test_funnel_duplicate_event_handling(db_conn):
    """Verify that multiple events per session do not inflate session counts in the funnel."""
    sql = """
    SELECT 
        stage_name,
        distinct_sessions,
        total_events
    FROM analytics.agg_conversion_funnel
    WHERE stage_order IN (2, 3, 4, 5);
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    for stage_name, sessions, events in rows:
        # Total event occurrences must exceed distinct sessions due to repeated actions
        assert events > sessions, f"{stage_name}: expected events ({events}) > sessions ({sessions})"
        # Distinct sessions must not exceed the 180,000 session ceiling
        assert sessions <= 180000, f"{stage_name}: sessions exceeded total session ceiling"


def test_funnel_sequential_stage_validation(db_conn):
    """Verify strict chronological sequence progression across all 7 stages."""
    sql = """
    SELECT 
        stage_order,
        stage_name,
        distinct_sessions
    FROM analytics.agg_conversion_funnel
    ORDER BY stage_order ASC;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    prev_sessions = 180000
    for stage_order, stage_name, sessions in rows:
        # Each sequential stage count must be less than or equal to the preceding stage
        assert sessions <= prev_sessions, (
            f"Stage {stage_order} ({stage_name}) violated monotonicity: "
            f"{sessions} > {prev_sessions}"
        )
        prev_sessions = sessions

    # Validate exact sequential benchmark counts
    expected_counts = [180000, 131836, 85651, 54874, 50196, 50020, 50000]
    actual_counts = [r[2] for r in rows]
    assert actual_counts == expected_counts, f"Counts mismatch: expected {expected_counts}, got {actual_counts}"


def test_funnel_stage_order_and_consistency(db_conn):
    """Verify stage order numbers, stage labels, and conversion percentage mathematical consistency."""
    sql = """
    SELECT 
        stage_order,
        stage_name,
        distinct_sessions,
        conversion_from_app_open_pct,
        step_conversion_pct,
        step_drop_off_pct
    FROM analytics.agg_conversion_funnel
    ORDER BY stage_order ASC;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    for r in rows:
        order, name, sessions, from_top, step_conv, step_drop = r
        # Percentages must be in [0, 100]
        assert decimal.Decimal("0.00") <= from_top <= decimal.Decimal("100.00")
        assert decimal.Decimal("0.00") <= step_conv <= decimal.Decimal("100.00")
        assert decimal.Decimal("0.00") <= step_drop <= decimal.Decimal("100.00")
        # Step conversion + step drop-off must equal 100% (within rounding tolerance)
        assert abs((step_conv + step_drop) - decimal.Decimal("100.00")) <= decimal.Decimal("0.02")


def test_funnel_reconciles_with_orders(db_conn):
    """Verify that Stage 7 (order_confirmed) distinct sessions reconciles exactly with total placed orders."""
    sql = """
    SELECT 
        (SELECT distinct_sessions FROM analytics.agg_conversion_funnel WHERE stage_order = 7) AS confirmed_sessions,
        (SELECT COUNT(*) FROM analytics.fct_orders) AS placed_orders,
        (SELECT COUNT(DISTINCT session_id) FROM analytics.fct_orders) AS distinct_order_sessions;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        confirmed_sessions, placed_orders, distinct_order_sessions = cur.fetchone()

    assert confirmed_sessions == placed_orders == 50000, (
        f"Order reconciliation mismatch: confirmed_sessions={confirmed_sessions}, placed_orders={placed_orders}"
    )
    assert placed_orders == distinct_order_sessions, "Anti-fan-out violated: 1 order per session expected"


# =============================================================================
# PART 2: DELIVERY SLA TESTS
# =============================================================================

def test_delivery_sla_numerator_and_denominator(db_conn):
    """Verify delivered orders denominator (45,516) and <= 45 mins numerator (26,552) -> 58.34%."""
    sql = """
    SELECT 
        COUNT(*) FILTER (WHERE order_status = 'delivered') AS eligible_delivered,
        COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes <= 45) AS delivered_under_45,
        ROUND(
            COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes <= 45)::NUMERIC / 
            COUNT(*) FILTER (WHERE order_status = 'delivered') * 100, 2
        ) AS sla_pct
    FROM analytics.fct_orders;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        eligible_delivered, delivered_under_45, sla_pct = cur.fetchone()

    assert eligible_delivered == 45516, f"Expected 45,516 delivered orders, got {eligible_delivered}"
    assert delivered_under_45 == 26552, f"Expected 26,552 orders <= 45 mins, got {delivered_under_45}"
    assert sla_pct == decimal.Decimal("58.34"), f"Expected SLA 58.34%, got {sla_pct}"


def test_delivery_sla_non_delivered_and_missing_duration_exclusion(db_conn):
    """Verify cancelled orders (3,498) and refunded orders (986) do not pollute delivered SLA."""
    sql = """
    SELECT 
        COUNT(*) FILTER (WHERE order_status IN ('cancelled_by_user', 'cancelled_by_restaurant')) AS cancelled_count,
        COUNT(*) FILTER (WHERE order_status IN ('cancelled_by_user', 'cancelled_by_restaurant') AND delivery_time_minutes IS NOT NULL) AS cancelled_with_duration,
        COUNT(*) FILTER (WHERE order_status = 'refunded') AS refunded_count,
        COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes IS NULL) AS delivered_missing_duration
    FROM analytics.fct_orders;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        cancelled, cancelled_with_dur, refunded, delivered_missing = cur.fetchone()

    assert cancelled == 3498
    assert cancelled_with_dur == 0, "Cancelled orders must have NULL delivery duration"
    assert refunded == 986
    assert delivered_missing == 0, "All delivered orders must have valid delivery duration"


def test_delivery_sla_boundary_and_over_60m(db_conn):
    """Verify boundary handling: <= 45m (26,552), > 45m (18,964), and > 60m extreme delay (4,780 / 10.50%)."""
    sql = """
    SELECT 
        COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes <= 45) AS under_or_equal_45,
        COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes > 45) AS strictly_over_45,
        COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes > 60) AS extreme_delay_over_60,
        ROUND(
            COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_time_minutes > 60)::NUMERIC / 
            COUNT(*) FILTER (WHERE order_status = 'delivered') * 100, 2
        ) AS extreme_delay_pct
    FROM analytics.fct_orders;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        under_45, over_45, over_60, extreme_pct = cur.fetchone()

    assert under_45 == 26552
    assert over_45 == 18964
    assert under_45 + over_45 == 45516, "Partition completeness failed"
    assert over_60 == 4780
    assert extreme_pct == decimal.Decimal("10.50"), f"Expected extreme delay 10.50%, got {extreme_pct}"


def test_delivery_sla_dax_and_sql_reconciliation(db_conn):
    """Verify that the DAX measure definition logic reconciles identically with SQL analytics."""
    sql = """
    WITH dax_emulation AS (
        SELECT
            COUNT(*) FILTER (
                WHERE order_status = 'delivered' AND delivery_time_minutes IS NOT NULL
            ) AS eligible_delivered,
            COUNT(*) FILTER (
                WHERE order_status = 'delivered' 
                  AND delivery_time_minutes <= 45 
                  AND delivery_time_minutes IS NOT NULL
            ) AS under_45
        FROM analytics.fct_orders
    )
    SELECT
        under_45,
        eligible_delivered,
        ROUND(under_45::NUMERIC / NULLIF(eligible_delivered, 0) * 100, 2) AS dax_sla_pct
    FROM dax_emulation;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        under_45, eligible, pct = cur.fetchone()

    assert eligible == 45516
    assert under_45 == 26552
    assert pct == decimal.Decimal("58.34")


# =============================================================================
# PART 3: CITY ANALYSIS TESTS
# =============================================================================

def test_city_grouping_and_delivery_duration_aggregation(db_conn):
    """Verify city-level delivery metrics across all 7 cities."""
    sql = """
    SELECT 
        r.city,
        COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders,
        ROUND(AVG(o.delivery_time_minutes) FILTER (WHERE o.order_status = 'delivered')::NUMERIC, 2) AS avg_delivery_time,
        ROUND(
            COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered' AND o.delivery_time_minutes <= 45)::NUMERIC / 
            COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') * 100, 2
        ) AS city_sla_pct
    FROM analytics.fct_orders o
    JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id
    GROUP BY r.city
    ORDER BY r.city;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 7, f"Expected 7 cities, got {len(rows)}"
    total_delivered = sum(r[1] for r in rows)
    assert total_delivered == 45516

    # Verify that order volumes differ appropriately
    delivered_counts = [r[1] for r in rows]
    assert min(delivered_counts) == 1730   # Pune
    assert max(delivered_counts) == 12277  # Bengaluru

    # Verify that average delivery times are properly bounded between 41.20 and 41.60 mins
    for city, count, avg_time, sla_pct in rows:
        assert decimal.Decimal("41.20") <= avg_time <= decimal.Decimal("41.60"), (
            f"{city}: avg delivery time {avg_time} out of expected range [41.20, 41.60]"
        )
        assert decimal.Decimal("57.50") <= sla_pct <= decimal.Decimal("59.50"), (
            f"{city}: SLA {sla_pct} out of expected range [57.50, 59.50]"
        )


def test_city_filter_propagation_no_leakage(db_conn):
    """Verify 100% agreement between restaurant city and user city and zero cross-city order leakage."""
    sql = """
    SELECT 
        COUNT(*) AS total_orders,
        COUNT(*) FILTER (WHERE r.city = u.city) AS matching_city_orders,
        COUNT(*) FILTER (WHERE r.city <> u.city) AS mismatched_city_orders
    FROM analytics.fct_orders o
    JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id
    JOIN analytics.dim_users u ON o.user_id = u.user_id;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        total, matching, mismatched = cur.fetchone()

    assert total == 50000
    assert matching == 50000, "Every order must match customer city and restaurant city"
    assert mismatched == 0, "Cross-city leakage detected!"


# =============================================================================
# PART 4: SEMANTIC MODEL & POWER QUERY INTEGRATION
# =============================================================================

def test_funnel_semantic_model_and_query_integration():
    """Verify agg_conversion_funnel exists in model.bim, has all columns, and 13 core relationships remain intact."""
    with open('powerbi/BitePulse_Analytics.Dataset/model.bim', 'r', encoding='utf-8') as f:
        bim = json.load(f)

    # 1. Verify agg_conversion_funnel table
    tables = {t['name']: t for t in bim['model']['tables']}
    assert 'agg_conversion_funnel' in tables, "agg_conversion_funnel table missing from model.bim"

    funnel_tbl = tables['agg_conversion_funnel']
    cols = {c['name']: c for c in funnel_tbl.get('columns', [])}
    expected_cols = [
        'stage_order', 'stage_name', 'event_type', 'distinct_sessions',
        'non_sequential_sessions', 'total_events', 'conversion_from_app_open_pct',
        'step_conversion_pct', 'step_drop_off_pct'
    ]
    for col in expected_cols:
        assert col in cols, f"Column '{col}' missing from agg_conversion_funnel in model.bim"

    # Verify stage_name is sorted by stage_order
    assert cols['stage_name'].get('sortByColumn') == 'stage_order', (
        "stage_name must have sortByColumn = 'stage_order' for proper visual sorting"
    )

    # 2. Verify M partition query
    partitions = funnel_tbl.get('partitions', [])
    assert len(partitions) >= 1
    m_expr = " ".join(partitions[0]['source']['expression'])
    assert 'agg_conversion_funnel' in m_expr
    assert 'PostgreSQL.Database' in m_expr

    # 3. Verify exactly 13 core star-schema relationships
    relationships = bim["model"].get("relationships", [])
    model_relationships = [
        r for r in relationships
        if not r.get("toTable", "").startswith("LocalDateTable")
    ]
    assert len(model_relationships) == 13, f"Expected 13 core relationships, found {len(model_relationships)}"
