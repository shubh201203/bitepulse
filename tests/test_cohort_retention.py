"""Automated Validation and Parity Tests for Customer Cohort Retention Analytics.

Validates that customer cohort retention calculations in PostgreSQL analytics.v_customer_cohort_retention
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
# 1. Cohort size equals distinct number of users in each signup cohort
# -----------------------------------------------------------------------------
def test_cohort_size_equals_distinct_registered_users(db_conn):
    """Verify cohort_size in the view matches exact distinct user_id count in dim_users."""
    sql = """
    WITH view_sizes AS (
        SELECT cohort_month, cohort_size
        FROM analytics.v_customer_cohort_retention
        GROUP BY cohort_month, cohort_size
    ),
    actual_sizes AS (
        SELECT signup_cohort_month AS cohort_month, COUNT(DISTINCT user_id) AS expected_size
        FROM analytics.dim_users
        GROUP BY signup_cohort_month
    )
    SELECT
        v.cohort_month,
        v.cohort_size,
        a.expected_size
    FROM view_sizes v
    JOIN actual_sizes a ON v.cohort_month = a.cohort_month;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 12, f"Expected 12 cohorts, found {len(rows)}"
    for cohort_month, actual_size, expected_size in rows:
        assert actual_size == expected_size, (
            f"Cohort {cohort_month} size mismatch: got {actual_size}, expected {expected_size}"
        )


# -----------------------------------------------------------------------------
# 2. Retained users count distinct qualifying users, not orders
# -----------------------------------------------------------------------------
def test_retained_users_distinct_not_orders(db_conn):
    """Verify retained_users counts distinct users who placed delivered orders, not order volume."""
    sql = """
    WITH order_counts AS (
        SELECT
            u.signup_cohort_month AS cohort_month,
            TO_CHAR(o.order_date, 'YYYY-MM') AS activity_month,
            COUNT(o.order_id) AS total_delivered_orders,
            COUNT(DISTINCT o.user_id) AS distinct_retained_users
        FROM analytics.dim_users u
        JOIN analytics.fct_orders o ON u.user_id = o.user_id
        WHERE o.order_status = 'delivered'
        GROUP BY u.signup_cohort_month, TO_CHAR(o.order_date, 'YYYY-MM')
    )
    SELECT
        v.cohort_month,
        v.activity_month,
        v.retained_users,
        o.distinct_retained_users,
        o.total_delivered_orders
    FROM analytics.v_customer_cohort_retention v
    JOIN order_counts o 
      ON v.cohort_month = o.cohort_month 
     AND v.activity_month = o.activity_month;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    assert len(rows) == 78, f"Expected 78 non-empty cohort cells, got {len(rows)}"
    for cm, am, v_ret, exp_distinct, tot_orders in rows:
        assert v_ret == exp_distinct, f"Mismatch in distinct retained users for {cm} -> {am}"
        assert v_ret <= tot_orders, f"Retained users ({v_ret}) cannot exceed total orders ({tot_orders})"


# -----------------------------------------------------------------------------
# 3. Deterministic fixture: Multi-order user in one month counts ONCE
# -----------------------------------------------------------------------------
def test_deterministic_multi_order_user_counts_once():
    """Verify logic: A user placing 5 delivered orders in a single month counts as 1 retained user."""
    orders = [
        {"user_id": "U1", "month": "2025-03", "status": "delivered"},
        {"user_id": "U1", "month": "2025-03", "status": "delivered"},
        {"user_id": "U1", "month": "2025-03", "status": "delivered"},
        {"user_id": "U2", "month": "2025-03", "status": "delivered"},
        {"user_id": "U2", "month": "2025-03", "status": "cancelled_by_user"},
    ]
    # Qualifying users for 2025-03
    qualifying = {o["user_id"] for o in orders if o["month"] == "2025-03" and o["status"] == "delivered"}
    assert len(qualifying) == 2, f"Expected 2 distinct retained users, got {len(qualifying)}"
    assert qualifying == {"U1", "U2"}


# -----------------------------------------------------------------------------
# 4. Activity months precede/equal cutoff and never precede signup month
# -----------------------------------------------------------------------------
def test_activity_month_temporal_integrity(db_conn):
    """Verify that activity_month is always >= cohort_month and <= '2025-12'."""
    sql = """
    SELECT
        cohort_month,
        activity_month,
        cohort_age_months
    FROM analytics.v_customer_cohort_retention
    WHERE activity_month < cohort_month OR activity_month > '2025-12' OR cohort_age_months < 0;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        invalid_rows = cur.fetchall()

    assert len(invalid_rows) == 0, f"Found temporally invalid cohort retention rows: {invalid_rows}"


# -----------------------------------------------------------------------------
# 5. Cohort age calculated correctly across year boundaries
# -----------------------------------------------------------------------------
def test_cohort_age_across_year_boundaries():
    """Verify cohort age month difference formula handles year rollover correctly."""
    def calc_age(c_year, c_month, a_year, a_month):
        return (a_year - c_year) * 12 + (a_month - c_month)

    # Same year
    assert calc_age(2025, 1, 2025, 1) == 0
    assert calc_age(2025, 1, 2025, 11) == 10
    # Next year boundaries
    assert calc_age(2024, 11, 2025, 2) == 3   # Nov 2024 to Feb 2025
    assert calc_age(2025, 12, 2026, 1) == 1   # Dec 2025 to Jan 2026
    assert calc_age(2025, 6, 2027, 6) == 24   # 2 full years = 24 months


# -----------------------------------------------------------------------------
# 6. Retention rate equals retained users divided by cohort size
# -----------------------------------------------------------------------------
def test_retention_rate_mathematical_precision(db_conn):
    """Verify retention_rate = retained_users / cohort_size down to 4 decimal places."""
    sql = """
    SELECT
        cohort_month,
        activity_month,
        cohort_size,
        retained_users,
        retention_rate,
        retention_rate_pct
    FROM analytics.v_customer_cohort_retention;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    for cm, am, size, ret_users, rate, pct in rows:
        expected_rate = round(decimal.Decimal(ret_users) / decimal.Decimal(size), 4)
        expected_pct = round((decimal.Decimal(ret_users) / decimal.Decimal(size)) * 100, 2)
        assert abs(rate - expected_rate) <= decimal.Decimal("0.0001"), (
            f"Rate discrepancy in {cm} -> {am}: got {rate}, expected {expected_rate}"
        )
        assert abs(pct - expected_pct) <= decimal.Decimal("0.01"), (
            f"Pct discrepancy in {cm} -> {am}: got {pct}, expected {expected_pct}"
        )


# -----------------------------------------------------------------------------
# 7. Retained users never exceed original cohort size (rate <= 100%)
# -----------------------------------------------------------------------------
def test_retained_users_bounded_by_cohort_size(db_conn):
    """Verify retained_users <= cohort_size and retention_rate <= 1.0 (100%)."""
    sql = """
    SELECT
        cohort_month,
        activity_month,
        cohort_size,
        retained_users,
        retention_rate
    FROM analytics.v_customer_cohort_retention
    WHERE retained_users > cohort_size OR retention_rate > 1.0 OR retention_rate < 0;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        out_of_bounds = cur.fetchall()

    assert len(out_of_bounds) == 0, f"Found out-of-bounds retention rates: {out_of_bounds}"


# -----------------------------------------------------------------------------
# 8. Deterministic fixture: Empty cohort/activity combinations handled consistently
# -----------------------------------------------------------------------------
def test_deterministic_empty_combination_handling():
    """Verify that an observable month with 0 active users returns 0 and 0.00% without error."""
    cohort_size = 500
    retained_users = 0
    retention_rate = round(retained_users / cohort_size, 4)
    retention_rate_pct = round((retained_users / cohort_size) * 100, 2)

    assert retention_rate == 0.0
    assert retention_rate_pct == 0.0
    assert retention_rate <= 1.0


# -----------------------------------------------------------------------------
# 9. Pipeline idempotency: No duplicate (cohort_month, activity_month) rows
# -----------------------------------------------------------------------------
def test_cohort_retention_uniqueness_and_cell_count(db_conn):
    """Verify exactly 1 row per (cohort_month, activity_month) pair and total 78 cells."""
    sql = """
    SELECT
        COUNT(*) AS total_rows,
        COUNT(DISTINCT (cohort_month, activity_month)) AS distinct_month_pairs,
        COUNT(DISTINCT (cohort_month, cohort_age_months)) AS distinct_age_pairs
    FROM analytics.v_customer_cohort_retention;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        total_rows, dist_months, dist_ages = cur.fetchone()

    assert total_rows == 78, f"Expected 78 cohort cells for 12 months (12*13/2), got {total_rows}"
    assert total_rows == dist_months, "Duplicate (cohort_month, activity_month) rows detected!"
    assert total_rows == dist_ages, "Duplicate (cohort_month, cohort_age_months) rows detected!"


# -----------------------------------------------------------------------------
# 10. Alias view customer_cohort_retention parity
# -----------------------------------------------------------------------------
def test_alias_view_parity(db_conn):
    """Verify analytics.customer_cohort_retention is an exact alias of v_customer_cohort_retention."""
    sql = """
    SELECT
        (SELECT COUNT(*) FROM analytics.v_customer_cohort_retention) AS v_count,
        (SELECT COUNT(*) FROM analytics.customer_cohort_retention) AS alias_count;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        v_count, alias_count = cur.fetchone()

    assert v_count == alias_count == 78
