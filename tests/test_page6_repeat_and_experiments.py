"""Automated Validation and Parity Tests for BitePulse Page 6 & Task 11:
Monthly Repeat Purchase Trend Audit and A/B Experiment Conversion Visual.

Validates:
1. Monthly Repeat Customers (delivered orders only, prior purchase history) across all 12 months.
2. Preservation of overall [Repeat Customers] KPI measure (8,608) and Visual 3 layout.
3. A/B experiment assignment & post-exposure conversion reconciliation for all 4 variant cells:
   - EXP_CHECKOUT_ONE_CLICK: Control 76.90% (1,934/2,515), Treatment 77.71% (1,959/2,521), +0.81 pp
   - EXP_DYNAMIC_DELIVERY_FEE: Control 78.19% (1,943/2,485), Treatment 77.77% (1,928/2,479), -0.42 pp
4. Semantic model DAX definitions ([Monthly Repeat Customers], [Converted Experiment Users]) and
   Visual 1 Y-axis measure binding (_Measures.Experiment Conversion Rate %) in report.json.
5. Preservation of Pages 1-5, Page 6 layout, and 13 core relationships.
"""

from __future__ import annotations

import decimal
import json
from pathlib import Path
import pytest

from src.database.connection import get_connection, test_connection as check_db_connection

MODEL_BIM_PATH = Path("powerbi/BitePulse_Analytics.Dataset/model.bim")
REPORT_JSON_PATH = Path("powerbi/BitePulse_Analytics.Report/report.json")
DAX_FILE_PATH = Path("powerbi/dax_measures.dax")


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
# PART 1: MONTHLY REPEAT PURCHASE TREND VALIDATION
# =============================================================================

def test_monthly_repeat_customers_delivered_reconciliation(db_conn):
    """Verify month-aware delivered repeat customers against PostgreSQL across all 12 months."""
    sql = """
    WITH delivered_orders AS (
        SELECT
            user_id,
            order_id,
            order_date,
            order_timestamp,
            TO_CHAR(order_date, 'YYYY-MM') AS year_month,
            ROW_NUMBER() OVER (
                PARTITION BY user_id
                ORDER BY order_timestamp ASC, order_id ASC
            ) AS delivered_seq_num
        FROM analytics.fct_orders
        WHERE order_status = 'delivered'
    ),
    user_first_delivered AS (
        SELECT user_id, MIN(order_timestamp) AS first_delivered_ts
        FROM delivered_orders
        GROUP BY user_id
    )
    SELECT
        d.year_month,
        COUNT(DISTINCT d.user_id) AS active_delivered_customers,
        COUNT(DISTINCT d.user_id) FILTER (
            WHERE d.order_timestamp > ufd.first_delivered_ts
        ) AS monthly_repeat_customers_ts,
        COUNT(DISTINCT d.user_id) FILTER (
            WHERE d.delivered_seq_num >= 2
        ) AS monthly_repeat_customers_cum
    FROM delivered_orders d
    JOIN user_first_delivered ufd ON d.user_id = ufd.user_id
    GROUP BY d.year_month
    ORDER BY d.year_month ASC;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 12, f"Expected 12 months in 2025, got {len(rows)}"

    expected_monthly_repeat = {
        "2025-01": 25,
        "2025-02": 127,
        "2025-03": 325,
        "2025-04": 594,
        "2025-05": 952,
        "2025-06": 1285,
        "2025-07": 1725,
        "2025-08": 2115,
        "2025-09": 2589,
        "2025-10": 3189,
        "2025-11": 3666,
        "2025-12": 4750,
    }

    for ym, active_deliv, repeat_ts, repeat_cum in rows:
        # Both timestamp-history and cumulative-through-month-end >= 2 definitions must match identically
        assert repeat_ts == repeat_cum, f"{ym}: mismatch between ts ({repeat_ts}) and cum ({repeat_cum})"
        assert repeat_ts <= active_deliv, f"{ym}: repeat customers ({repeat_ts}) exceeded active delivered ({active_deliv})"
        assert repeat_ts == expected_monthly_repeat[ym], (
            f"{ym}: expected {expected_monthly_repeat[ym]} repeat customers, got {repeat_ts}"
        )


def test_monthly_repeat_excludes_cancelled_and_refunded(db_conn):
    """Verify delivered-only repeat logic excludes non-delivered orders (cancelled/refunded)."""
    sql = """
    WITH all_placed_in_month AS (
        SELECT
            TO_CHAR(order_date, 'YYYY-MM') AS ym,
            user_id,
            COUNT(*) AS cnt
        FROM analytics.fct_orders
        GROUP BY TO_CHAR(order_date, 'YYYY-MM'), user_id
    ),
    deliv_in_month AS (
        SELECT
            TO_CHAR(order_date, 'YYYY-MM') AS ym,
            user_id,
            COUNT(*) AS cnt
        FROM analytics.fct_orders
        WHERE order_status = 'delivered'
        GROUP BY TO_CHAR(order_date, 'YYYY-MM'), user_id
    )
    SELECT
        p.ym,
        COUNT(DISTINCT p.user_id) FILTER (WHERE p.cnt > 1) AS placed_2plus,
        COUNT(DISTINCT d.user_id) FILTER (WHERE d.cnt > 1) AS deliv_2plus
    FROM all_placed_in_month p
    LEFT JOIN deliv_in_month d ON p.ym = d.ym AND p.user_id = d.user_id
    GROUP BY p.ym
    ORDER BY p.ym;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    for ym, placed_2plus, deliv_2plus in rows:
        assert placed_2plus > deliv_2plus, (
            f"{ym}: expected placed_2plus ({placed_2plus}) > deliv_2plus ({deliv_2plus})"
        )


def test_overall_repeat_customers_measure_preserved(db_conn):
    """Verify overall [Repeat Customers] KPI measure in model.bim is untouched and still equals 8,608."""
    with open(MODEL_BIM_PATH, "r", encoding="utf-8") as f:
        bim = json.load(f)

    measures = {
        m["name"]: m
        for t in bim["model"]["tables"] if t["name"] == "_Measures"
        for m in t.get("measures", [])
    }

    assert "Repeat Customers" in measures
    assert measures["Repeat Customers"]["expression"] == (
        "COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) > 1))"
    )

    assert "Monthly Repeat Customers" in measures
    mr_expr = measures["Monthly Repeat Customers"]["expression"]
    assert "order_status" in mr_expr and '"delivered"' in mr_expr
    assert "dim_date" in mr_expr

    # Verify PostgreSQL overall repeat customer count (8,608)
    with db_conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) FROM (
                SELECT user_id FROM analytics.fct_orders GROUP BY user_id HAVING COUNT(*) > 1
            ) t;
        """)
        assert cur.fetchone()[0] == 8608


# =============================================================================
# PART 2: A/B EXPERIMENT CONVERSION VISUAL VALIDATION (TASK 11)
# =============================================================================

def test_ab_experiment_variant_conversion_reconciliation(db_conn):
    """Reconcile assigned users, post-exposure converted users, and conversion rates across all 4 variants."""
    sql = """
    WITH user_post_exposure_orders AS (
        SELECT
            exp.experiment_id,
            exp.variant,
            exp.user_id,
            COUNT(o.order_id) AS post_exposure_orders
        FROM analytics.fct_experiment_assignments exp
        LEFT JOIN analytics.fct_orders o
            ON exp.user_id = o.user_id
            AND o.order_timestamp >= exp.assigned_at
        GROUP BY exp.experiment_id, exp.variant, exp.user_id
    )
    SELECT
        experiment_id,
        variant,
        COUNT(user_id) AS assigned_users,
        COUNT(user_id) FILTER (WHERE post_exposure_orders > 0) AS converted_users,
        ROUND(
            COUNT(user_id) FILTER (WHERE post_exposure_orders > 0)::NUMERIC / COUNT(user_id) * 100,
            2
        ) AS conversion_rate_pct
    FROM user_post_exposure_orders
    GROUP BY experiment_id, variant
    ORDER BY experiment_id, variant;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    results = {(exp_id, var): (assigned, converted, rate) for exp_id, var, assigned, converted, rate in rows}
    assert len(results) == 4

    assert results[("EXP_CHECKOUT_ONE_CLICK", "control")] == (2515, 1934, decimal.Decimal("76.90"))
    assert results[("EXP_CHECKOUT_ONE_CLICK", "treatment")] == (2521, 1959, decimal.Decimal("77.71"))
    assert results[("EXP_DYNAMIC_DELIVERY_FEE", "control")] == (2485, 1943, decimal.Decimal("78.19"))
    assert results[("EXP_DYNAMIC_DELIVERY_FEE", "treatment")] == (2479, 1928, decimal.Decimal("77.77"))

    # Verify percentage point differences
    one_click_diff = results[("EXP_CHECKOUT_ONE_CLICK", "treatment")][2] - results[("EXP_CHECKOUT_ONE_CLICK", "control")][2]
    dyn_fee_diff = results[("EXP_DYNAMIC_DELIVERY_FEE", "treatment")][2] - results[("EXP_DYNAMIC_DELIVERY_FEE", "control")][2]
    assert one_click_diff == decimal.Decimal("0.81")
    assert dyn_fee_diff == decimal.Decimal("-0.42")


def test_pre_exposure_leakage_root_cause_verified(db_conn):
    """Confirm that ignoring order_timestamp >= assigned_at caused 84.35% / 83.66% treatment inflation."""
    sql = """
    SELECT
        exp.experiment_id,
        exp.variant,
        ROUND(
            COUNT(DISTINCT CASE WHEN o.order_id IS NOT NULL THEN exp.user_id END)::NUMERIC /
            COUNT(DISTINCT exp.user_id) * 100,
            2
        ) AS leaked_any_order_rate_pct
    FROM analytics.fct_experiment_assignments exp
    LEFT JOIN analytics.fct_orders o ON exp.user_id = o.user_id
    WHERE exp.variant = 'treatment'
    GROUP BY exp.experiment_id, exp.variant;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = dict((r[0], r[2]) for r in cur.fetchall())

    assert rows["EXP_DYNAMIC_DELIVERY_FEE"] == decimal.Decimal("84.35")
    assert rows["EXP_CHECKOUT_ONE_CLICK"] == decimal.Decimal("83.66")


def test_agg_experiment_results_view_completeness_and_stats(db_conn):
    """Verify analytics.agg_experiment_results view has 4 rows, exact totals, no double-counting, and matching stats."""
    sql = """
    SELECT
        experiment_id,
        variant,
        assigned_users,
        converted_users,
        conversion_rate,
        conversion_rate_pct,
        conversion_difference_pp,
        z_statistic,
        p_value,
        statistical_significance
    FROM analytics.agg_experiment_results
    ORDER BY experiment_id ASC, variant ASC;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 4, f"Expected exactly 4 experiment/variant rows, got {len(rows)}"

    total_assigned = sum(r[2] for r in rows)
    total_converted = sum(r[3] for r in rows)
    assert total_assigned == 10000, f"Expected 10,000 assigned users, got {total_assigned}"
    assert total_converted == 7764, f"Expected 7,764 converted users, got {total_converted}"

    # Verify each user counted at most once per experiment in source assignments
    with db_conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*), COUNT(DISTINCT (experiment_id, user_id))
            FROM analytics.fct_experiment_assignments;
        """)
        assign_rows, distinct_pairs = cur.fetchone()
        assert assign_rows == distinct_pairs == 10000

        # Verify no pre-assignment orders are counted as converted
        cur.execute("""
            SELECT COUNT(DISTINCT exp.user_id)
            FROM analytics.fct_experiment_assignments exp
            JOIN analytics.fct_orders o ON exp.user_id = o.user_id
            WHERE o.order_timestamp >= exp.assigned_at;
        """)
        assert cur.fetchone()[0] == total_converted

    row_map = {(r[0], r[1]): r for r in rows}

    # EXP_CHECKOUT_ONE_CLICK
    c1 = row_map[("EXP_CHECKOUT_ONE_CLICK", "control")]
    t1 = row_map[("EXP_CHECKOUT_ONE_CLICK", "treatment")]
    assert c1[2] == 2515 and c1[3] == 1934 and c1[4] == decimal.Decimal("0.7690") and c1[5] == decimal.Decimal("76.90")
    assert t1[2] == 2521 and t1[3] == 1959 and t1[4] == decimal.Decimal("0.7771") and t1[5] == decimal.Decimal("77.71")
    assert c1[6] == t1[6] == decimal.Decimal("0.81")
    assert c1[7] == t1[7] == decimal.Decimal("0.685")
    assert c1[8] == t1[8] == decimal.Decimal("0.4934")
    assert "FAIL TO REJECT H0" in c1[9]

    # EXP_DYNAMIC_DELIVERY_FEE
    c2 = row_map[("EXP_DYNAMIC_DELIVERY_FEE", "control")]
    t2 = row_map[("EXP_DYNAMIC_DELIVERY_FEE", "treatment")]
    assert c2[2] == 2485 and c2[3] == 1943 and c2[4] == decimal.Decimal("0.7819") and c2[5] == decimal.Decimal("78.19")
    assert t2[2] == 2479 and t2[3] == 1928 and t2[4] == decimal.Decimal("0.7777") and t2[5] == decimal.Decimal("77.77")
    assert c2[6] == t2[6] == decimal.Decimal("-0.42")
    assert c2[7] == t2[7] == decimal.Decimal("-0.354")
    assert c2[8] == t2[8] == decimal.Decimal("0.7237")
    assert "FAIL TO REJECT H0" in c2[9]


def test_experiment_dax_and_report_visual_repaired():
    """Verify agg_experiment_results integration, non-iterative DAX measures, and Visual 1 binding."""
    with open(MODEL_BIM_PATH, "r", encoding="utf-8") as f:
        bim = json.load(f)

    tables = {t["name"]: t for t in bim["model"]["tables"]}
    assert "agg_experiment_results" in tables, "agg_experiment_results must exist in model.bim"
    exp_tbl = tables["agg_experiment_results"]
    assert not exp_tbl.get("isHidden", False), "agg_experiment_results must be visible (Enable Load)"

    # Verify all required columns and summarizeBy='average' for conversion_rate
    exp_cols = {c["name"]: c for c in exp_tbl.get("columns", [])}
    required_cols = {
        "experiment_id", "variant", "assigned_users", "converted_users",
        "conversion_rate", "conversion_difference_pp", "z_statistic",
        "p_value", "statistical_significance"
    }
    assert required_cols.issubset(set(exp_cols.keys()))
    assert exp_cols["conversion_rate"].get("summarizeBy") == "average", (
        "conversion_rate must NOT sum percentages; expected summarizeBy='average'"
    )
    assert exp_cols["conversion_rate"].get("formatString") == "0.00%"

    # Verify M partition connects to analytics.agg_experiment_results
    partitions = exp_tbl.get("partitions", [])
    assert len(partitions) >= 1
    p_src = partitions[0].get("source", {})
    assert p_src.get("type") == "m"
    m_expr = " ".join(p_src.get("expression", []))
    assert 'Item="agg_experiment_results"' in m_expr
    assert "PostgreSQL.Database" in m_expr

    # Verify Power Query file has agg_experiment_results
    m_path = Path("powerbi/power_query_m/all_queries.m")
    assert "agg_experiment_results" in m_path.read_text(encoding="utf-8")

    # Verify _Measures uses fast agg_experiment_results aggregation (not slow per-user FILTER iteration)
    measures = {
        m["name"]: m
        for m in tables["_Measures"].get("measures", [])
    }
    assert "agg_experiment_results" in measures["Assigned Users"]["expression"]
    assert "agg_experiment_results" in measures["Converted Experiment Users"]["expression"]
    assert "FILTER" not in measures["Converted Experiment Users"]["expression"]

    # Check report.json Page 6 Visual 1 & preservation of Visual 3 and Pages 1-5
    with open(REPORT_JSON_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)

    sections = report["sections"]
    assert len(sections) == 6
    sec6 = next(s for s in sections if s["name"] == "Section_06_RetentionExperimentation")
    vcs = sec6["visualContainers"]
    assert len(vcs) == 11, "All 11 visual containers on Page 6 must be preserved"

    # Visual 1: Control vs Treatment Conversion Rate using agg_experiment_results
    v1_cfg = json.loads(vcs[0]["config"])
    v1_proj = v1_cfg["singleVisual"]["projections"]
    assert v1_proj["Category"][0]["queryRef"] == "agg_experiment_results.experiment_id"
    assert v1_proj["Series"][0]["queryRef"] == "agg_experiment_results.variant"
    assert v1_proj["Y"][0]["queryRef"] == "Avg(agg_experiment_results.conversion_rate)"
    v1_select = v1_cfg["singleVisual"]["prototypeQuery"]["Select"]
    rate_sel = next(s for s in v1_select if "Aggregation" in s)
    assert rate_sel["Aggregation"]["Function"] == 1, "conversion_rate must use Average (Function=1), not Sum"

    # Visual 3: Monthly Repeat Purchase Trend uses Monthly Repeat Customers
    v3_cfg = json.loads(vcs[2]["config"])
    assert v3_cfg["singleVisual"]["projections"]["Category"][0]["queryRef"] == "dim_date.YearMonth"
    assert v3_cfg["singleVisual"]["projections"]["Y"][0]["queryRef"] == "_Measures.Monthly Repeat Customers"

    # Verify dax_measures.dax contains Monthly Repeat Customers and updated Converted Experiment Users
    dax_text = DAX_FILE_PATH.read_text(encoding="utf-8")
    assert "[Monthly Repeat Customers]" in dax_text
    assert "agg_experiment_results" in dax_text

    # Verify 13 core relationships intact and NO extra relationships added
    relationships = bim["model"].get("relationships", [])
    model_relationships = [
        r for r in relationships
        if not r.get("toTable", "").startswith("LocalDateTable")
    ]
    assert len(model_relationships) == 13
    for rel in model_relationships:
        assert rel.get("fromTable") != "agg_experiment_results" and rel.get("toTable") != "agg_experiment_results"
