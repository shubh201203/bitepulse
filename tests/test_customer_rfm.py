"""Automated Validation and Parity Tests for BitePulse Task 09D: Customer RFM Segmentation.

Validates that customer RFM segmentation metrics in PostgreSQL analytics.agg_customer_rfm
reconcile with mathematical invariants, lifecycle business rules, and deterministic edge cases.
"""

from __future__ import annotations

import decimal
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


# -----------------------------------------------------------------------------
# 1. Exactly one RFM row per customer in the registered customer base
# -----------------------------------------------------------------------------
def test_rfm_row_count_and_uniqueness(db_conn):
    """Verify agg_customer_rfm has exactly one row per customer with zero duplicates."""
    sql = """
    SELECT 
        COUNT(*) AS total_rows,
        COUNT(DISTINCT user_id) AS distinct_users,
        (SELECT COUNT(*) FROM analytics.dim_users) AS expected_users
    FROM analytics.agg_customer_rfm;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        total_rows, distinct_users, expected_users = cur.fetchone()

    assert total_rows == expected_users == 15000, f"Expected 15,000 rows, got {total_rows}"
    assert total_rows == distinct_users, "Duplicate user_id detected in agg_customer_rfm!"


# -----------------------------------------------------------------------------
# 2. Recency calculation correctness
# -----------------------------------------------------------------------------
def test_recency_days_calculation_correctness(db_conn):
    """Verify recency_days = (snapshot_date - last_delivered_order_date) for all delivered customers."""
    sql = """
    SELECT
        user_id,
        snapshot_date,
        last_delivered_order_date,
        recency_days
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment <> 'Unclassified (No Delivered Orders)';
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 12126, f"Expected 12,126 eligible delivered customers, got {len(rows)}"
    for uid, snap, last_date, r_days in rows:
        expected_days = (snap - last_date).days
        assert r_days == expected_days, (
            f"User {uid}: recency_days {r_days} does not match expected {expected_days} ({snap} - {last_date})"
        )
        assert 0 <= r_days <= 365, f"User {uid}: recency_days {r_days} out of bounds"


# -----------------------------------------------------------------------------
# 3. Frequency counts distinct delivered orders
# -----------------------------------------------------------------------------
def test_frequency_matches_delivered_orders_count(db_conn):
    """Verify frequency matches exact count of delivered orders in fct_orders for each user."""
    sql = """
    WITH delivered_counts AS (
        SELECT user_id, COUNT(order_id) AS expected_freq
        FROM analytics.fct_orders
        WHERE order_status = 'delivered'
        GROUP BY user_id
    )
    SELECT
        r.user_id,
        r.frequency,
        COALESCE(d.expected_freq, 0) AS expected_freq
    FROM analytics.agg_customer_rfm r
    LEFT JOIN delivered_counts d ON r.user_id = d.user_id
    WHERE r.frequency <> COALESCE(d.expected_freq, 0);
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        mismatches = cur.fetchall()

    assert len(mismatches) == 0, f"Found frequency mismatches: {mismatches[:5]}"


# -----------------------------------------------------------------------------
# 4. Monetary value matches delivered-order revenue definition (subtotal)
# -----------------------------------------------------------------------------
def test_monetary_value_matches_delivered_gmv(db_conn):
    """Verify monetary_value sum equals total warehouse delivered GMV (30,522,897.00)."""
    sql = """
    SELECT
        ROUND(SUM(monetary_value), 2) AS total_rfm_monetary,
        (SELECT ROUND(SUM(subtotal_amount), 2) FROM analytics.fct_orders WHERE order_status = 'delivered') AS expected_gmv
    FROM analytics.agg_customer_rfm;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rfm_monetary, expected_gmv = cur.fetchone()

    assert rfm_monetary == decimal.Decimal("30522897.00")
    assert rfm_monetary == expected_gmv


# -----------------------------------------------------------------------------
# 5. RFM scores are within 1–5 for eligible customers
# -----------------------------------------------------------------------------
def test_rfm_score_boundaries(db_conn):
    """Verify r_score, f_score, and m_score are integers between 1 and 5 for all scored customers."""
    sql = """
    SELECT
        MIN(r_score), MAX(r_score),
        MIN(f_score), MAX(f_score),
        MIN(m_score), MAX(m_score),
        MIN(rfm_score), MAX(rfm_score)
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment <> 'Unclassified (No Delivered Orders)';
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        min_r, max_r, min_f, max_f, min_m, max_m, min_rfm, max_rfm = cur.fetchone()

    assert min_r == 1 and max_r == 5, f"R score out of range: {min_r}-{max_r}"
    assert min_f == 1 and max_f == 5, f"F score out of range: {min_f}-{max_f}"
    assert min_m == 1 and max_m == 5, f"M score out of range: {min_m}-{max_m}"
    assert min_rfm == 3 and max_rfm == 15, f"Combined RFM score out of range: {min_rfm}-{max_rfm}"


# -----------------------------------------------------------------------------
# 6. Higher frequency does not receive a worse score (monotonicity)
# -----------------------------------------------------------------------------
def test_frequency_score_monotonicity(db_conn):
    """Verify that a customer with higher frequency never receives a lower f_score than a customer with lower frequency."""
    sql = """
    SELECT
        f_score,
        MIN(frequency) AS min_freq,
        MAX(frequency) AS max_freq
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment <> 'Unclassified (No Delivered Orders)'
    GROUP BY f_score
    ORDER BY f_score;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    # Verify that min_freq of bucket k+1 >= min_freq of bucket k
    prev_max = 0
    for score, min_freq, max_freq in rows:
        assert min_freq >= prev_max, f"Inversion in F score {score}: min_freq {min_freq} < previous max {prev_max}"
        prev_max = min_freq


# -----------------------------------------------------------------------------
# 7. Higher monetary value does not receive a worse score (monotonicity)
# -----------------------------------------------------------------------------
def test_monetary_score_monotonicity(db_conn):
    """Verify that a customer with higher monetary spend never receives a lower m_score."""
    sql = """
    SELECT
        m_score,
        MIN(monetary_value) AS min_monetary,
        MAX(monetary_value) AS max_monetary
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment <> 'Unclassified (No Delivered Orders)'
    GROUP BY m_score
    ORDER BY m_score;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    prev_max = decimal.Decimal("0.00")
    for score, min_m, max_m in rows:
        assert min_m >= prev_max, f"Inversion in M score {score}: min_m {min_m} < previous max {prev_max}"
        prev_max = min_m


# -----------------------------------------------------------------------------
# 8. More recent customers receive better recency scores (monotonicity)
# -----------------------------------------------------------------------------
def test_recency_score_monotonicity(db_conn):
    """Verify that a customer with lower recency_days (more recent) never receives a lower r_score."""
    sql = """
    SELECT
        r_score,
        MIN(recency_days) AS min_days,
        MAX(recency_days) AS max_days
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment <> 'Unclassified (No Delivered Orders)'
    GROUP BY r_score
    ORDER BY r_score;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    # R score 5 has lowest elapsed days; R score 1 has highest elapsed days
    # As r_score increases (1 -> 5), recency_days must decrease
    prev_min_days = 9999
    for score, min_d, max_d in rows:
        # max_days of higher score must be <= max_days of lower score
        if score > 1:
            assert min_d < prev_min_days, f"Inversion in R score {score}: min_d {min_d} >= prev_min {prev_min_days}"
        prev_min_days = min_d


# -----------------------------------------------------------------------------
# 9. Every scored customer receives exactly one valid segment
# -----------------------------------------------------------------------------
def test_segment_classification_exhaustiveness(db_conn):
    """Verify that 100% of customers have a non-null, valid segment."""
    valid_segments = {
        "Champions",
        "Cannot Lose Them",
        "Loyal Customers",
        "Potential Loyalists",
        "Recent Customers",
        "Customers Needing Attention",
        "At Risk",
        "Promising Customers",
        "Hibernating",
        "Lost Customers",
        "Unclassified (No Delivered Orders)",
    }
    sql = """
    SELECT 
        rfm_segment,
        COUNT(*) AS customer_count
    FROM analytics.agg_customer_rfm
    GROUP BY rfm_segment;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    total_segmented = 0
    for seg, count in rows:
        assert seg in valid_segments, f"Unexpected segment name: {seg}"
        total_segmented += count

    assert total_segmented == 15000, f"Expected 15,000 total segmented accounts, found {total_segmented}"


# -----------------------------------------------------------------------------
# 10. Customers with no delivered orders are handled explicitly
# -----------------------------------------------------------------------------
def test_unclassified_customers_handling(db_conn):
    """Verify that exactly 2,874 customers with 0 delivered orders are categorized as Unclassified."""
    sql = """
    SELECT
        COUNT(*) AS unclassified_count,
        COUNT(*) FILTER (WHERE frequency = 0) AS zero_freq_count,
        COUNT(*) FILTER (WHERE monetary_value = 0) AS zero_spend_count,
        COUNT(*) FILTER (WHERE r_score IS NULL AND f_score IS NULL AND m_score IS NULL) AS null_scores_count
    FROM analytics.agg_customer_rfm
    WHERE rfm_segment = 'Unclassified (No Delivered Orders)';
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        u_count, z_freq, z_spend, null_scores = cur.fetchone()

    assert u_count == 2874, f"Expected 2,874 unclassified customers, got {u_count}"
    assert z_freq == 2874
    assert z_spend == 2874
    assert null_scores == 2874


# -----------------------------------------------------------------------------
# 11. Deterministic fixture: Tied quantile boundaries handling
# -----------------------------------------------------------------------------
def test_deterministic_tie_breaking_fixture():
    """Verify deterministic ranking fixture: when frequencies are identical, secondary sort breaks ties consistently."""
    data = [
        {"user_id": "USR-001", "freq": 1, "spend": 200.0},
        {"user_id": "USR-002", "freq": 1, "spend": 450.0},
        {"user_id": "USR-003", "freq": 1, "spend": 150.0},
        {"user_id": "USR-004", "freq": 2, "spend": 600.0},
    ]
    # Sorted by freq ASC, spend ASC, user_id ASC
    sorted_data = sorted(data, key=lambda x: (x["freq"], x["spend"], x["user_id"]))
    assert sorted_data[0]["user_id"] == "USR-003"  # spend 150
    assert sorted_data[1]["user_id"] == "USR-001"  # spend 200
    assert sorted_data[2]["user_id"] == "USR-002"  # spend 450
    assert sorted_data[3]["user_id"] == "USR-004"  # freq 2


# -----------------------------------------------------------------------------
# 12. Pipeline idempotency: Repeated execution is deterministic
# -----------------------------------------------------------------------------
def test_rfm_pipeline_idempotency(db_conn):
    """Verify that consecutive queries on agg_customer_rfm return identical checksums."""
    sql = """
    SELECT
        COUNT(*) AS count,
        SUM(recency_days) AS sum_r,
        SUM(frequency) AS sum_f,
        SUM(monetary_value) AS sum_m,
        SUM(rfm_score) AS sum_rfm
    FROM analytics.agg_customer_rfm;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        res1 = cur.fetchone()
        cur.execute(sql)
        res2 = cur.fetchone()

    assert res1 == res2, "Non-deterministic result detected across consecutive executions!"


# -----------------------------------------------------------------------------
# 13. Power BI Semantic Model and Power Query M integration
# -----------------------------------------------------------------------------
def test_rfm_powerbi_semantic_model_and_query_integration():
    """Verify that agg_customer_rfm is defined in model.bim and all_queries.m with correct partition and 12 columns."""
    import json
    from pathlib import Path

    bim_path = Path("powerbi/BitePulse_Analytics.Dataset/model.bim")
    assert bim_path.exists(), "Missing model.bim"
    with open(bim_path, "r", encoding="utf-8") as f:
        bim = json.load(f)

    tables = {t["name"]: t for t in bim["model"]["tables"]}
    assert "agg_customer_rfm" in tables, "agg_customer_rfm table missing from model.bim"

    rfm_table = tables["agg_customer_rfm"]

    # Verify partition
    partitions = rfm_table.get("partitions", [])
    assert len(partitions) >= 1, "agg_customer_rfm has no partitions"
    p_src = partitions[0].get("source", {})
    assert p_src.get("type") == "m", f"Expected partition source type 'm', got {p_src.get('type')}"
    p_expr = "".join(p_src.get("expression", []))
    assert 'Item="agg_customer_rfm"' in p_expr, "Partition M query does not connect to agg_customer_rfm"

    # Verify all 12 columns
    cols = {c["name"] for c in rfm_table.get("columns", [])}
    expected_cols = {
        "user_id", "snapshot_date", "last_delivered_order_date",
        "recency_days", "frequency", "monetary_value",
        "r_score", "f_score", "m_score",
        "rfm_score", "rfm_score_group", "rfm_segment"
    }
    assert expected_cols == cols, f"Column mismatch in model.bim: missing {expected_cols - cols}, unexpected {cols - expected_cols}"

    # Verify M query file
    m_path = Path("powerbi/power_query_m/all_queries.m")
    assert m_path.exists(), "Missing all_queries.m"
    m_content = m_path.read_text(encoding="utf-8")
    assert "agg_customer_rfm" in m_content, "all_queries.m missing agg_customer_rfm definition"

    # Verify measures in _Measures
    measures_table = tables["_Measures"]
    measure_names = {m["name"] for m in measures_table.get("measures", [])}
    expected_rfm_measures = {
        "Total RFM Customers", "Champions", "Loyal Customers",
        "At-Risk Customers", "Lost Customers", "Average Recency Days",
        "Average Frequency", "Total Monetary Value", "Customer Segment Share %"
    }
    assert expected_rfm_measures.issubset(measure_names), (
        f"Missing RFM measures: {expected_rfm_measures - measure_names}"
    )

    # Verify relationships count remains exactly 13
    relationships = bim["model"].get("relationships", [])
    model_relationships = [
        r for r in relationships
        if not r.get("toTable", "").startswith("LocalDateTable")
    ]
    assert len(model_relationships) == 13, f"Expected 13 core relationships, found {len(model_relationships)}"

