"""Automated test suite for BitePulse Task 07 Analytical SQL Queries & Metrics.

Validates that all analytical SQL queries execute against the live PostgreSQL warehouse
and reconcile with mathematical invariants and processed source benchmarks.
"""

from __future__ import annotations

import decimal
from pathlib import Path
import pytest

from config.settings import settings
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


def test_executive_kpis_reconcile_with_source(db_conn):
    """Verify Query 1.1 matches verified processed dataset aggregates down to paise precision."""
    sql = """
    SELECT
        COUNT(order_id) AS total_placed_orders,
        COUNT(order_id) FILTER (WHERE order_status = 'delivered') AS total_delivered_orders,
        SUM(subtotal_amount) AS placed_gross_subtotal,
        SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered') AS delivered_revenue_gmv,
        SUM(delivery_fee) AS total_delivery_fees,
        SUM(discount_amount) AS total_discount_deductions,
        SUM(tip_amount) AS total_courier_tips,
        SUM(total_amount) AS customer_billed_total,
        SUM(platform_commission) AS platform_commission_revenue
    FROM analytics.fct_orders;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        row = cur.fetchone()

    total_orders, delivered_orders, placed_sub, delivered_gmv, fees, disc, tips, billed, comm = row

    assert total_orders == 50000
    assert delivered_orders == 45516
    assert placed_sub == decimal.Decimal("33527479.00")
    assert delivered_gmv == decimal.Decimal("30522897.00")
    assert fees == decimal.Decimal("1303472.00")
    assert disc == decimal.Decimal("1455336.15")
    assert tips == decimal.Decimal("416940.00")
    assert billed == decimal.Decimal("33792554.85")
    assert comm == decimal.Decimal("6077750.46")

    # Formula check: subtotal + fee - discount + tip == billed
    assert placed_sub + fees - disc + tips == billed


def test_order_item_rollup_to_orders(db_conn):
    """Verify that order item rollups match orders subtotal with zero discrepancy (anti-fan-out)."""
    sql = """
    WITH item_rollups AS (
        SELECT order_id, SUM(item_subtotal) AS calc_subtotal
        FROM analytics.fct_order_items
        GROUP BY order_id
    )
    SELECT
        COUNT(o.order_id) AS total_orders,
        COUNT(CASE WHEN o.subtotal_amount = r.calc_subtotal THEN 1 END) AS matched_orders,
        SUM(o.subtotal_amount) AS total_order_subtotal,
        SUM(r.calc_subtotal) AS total_item_subtotal
    FROM analytics.fct_orders o
    JOIN item_rollups r ON o.order_id = r.order_id;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        total_orders, matched_orders, order_sub, item_sub = cur.fetchone()

    assert total_orders == 50000
    assert matched_orders == 50000
    assert order_sub == decimal.Decimal("33527479.00")
    assert item_sub == decimal.Decimal("33527479.00")


def test_funnel_progression_and_denominator_integrity(db_conn):
    """Verify funnel stage monotonicity and conversion calculations."""
    sql = """
    WITH session_event_flags AS (
        SELECT
            session_id,
            BOOL_OR(event_type = 'app_open') AS has_app_open,
            BOOL_OR(event_type = 'view_restaurant') AS has_view_restaurant,
            BOOL_OR(event_type = 'view_menu_item') AS has_view_menu_item,
            BOOL_OR(event_type = 'add_to_cart') AS has_add_to_cart,
            BOOL_OR(event_type = 'initiate_checkout') AS has_initiate_checkout,
            BOOL_OR(event_type = 'order_confirmed') AS has_order_confirmed
        FROM analytics.fct_events
        GROUP BY session_id
    )
    SELECT
        COUNT(s.session_id) AS total_sessions,
        COUNT(s.session_id) FILTER (WHERE ef.has_app_open) AS s1,
        COUNT(s.session_id) FILTER (WHERE ef.has_view_restaurant) AS s2,
        COUNT(s.session_id) FILTER (WHERE ef.has_view_menu_item) AS s3,
        COUNT(s.session_id) FILTER (WHERE ef.has_add_to_cart) AS s4,
        COUNT(s.session_id) FILTER (WHERE ef.has_initiate_checkout) AS s5,
        COUNT(s.session_id) FILTER (WHERE ef.has_order_confirmed) AS s6
    FROM analytics.fct_sessions s
    LEFT JOIN session_event_flags ef ON s.session_id = ef.session_id;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        total, s1, s2, s3, s4, s5, s6 = cur.fetchone()

    assert total == 180000
    assert s1 == 180000
    assert s2 == 136307
    assert s3 == 103572
    assert s4 == 63056
    assert s5 == 58553
    assert s6 == 50000

    # Monotonic progression from view to confirmation
    assert total >= s1 >= s2 >= s3 >= s4 >= s5 >= s6


def test_rfm_segmentation_coverage(db_conn):
    """Verify that RFM segmentation assigns 100% of ordering customers with zero unclassified."""
    sql = """
    WITH customer_rfm_raw AS (
        SELECT
            user_id,
            DATE_PART('day', '2025-12-31 23:59:59'::TIMESTAMP - MAX(order_timestamp)) AS recency_days,
            COUNT(order_id) AS frequency,
            SUM(subtotal_amount) AS monetary
        FROM analytics.fct_orders
        GROUP BY user_id
    ),
    rfm_scores AS (
        SELECT
            user_id,
            NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
            NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
            NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
        FROM customer_rfm_raw
    ),
    rfm_segments AS (
        SELECT
            user_id,
            CASE
                WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
                WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
                WHEN r_score >= 4 AND f_score BETWEEN 2 AND 3 THEN 'Potential Loyalists'
                WHEN r_score >= 4 AND f_score = 1 THEN 'Recent Customers'
                WHEN r_score BETWEEN 2 AND 3 AND f_score >= 3 THEN 'At Risk'
                WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
                ELSE 'About to Sleep / Average'
            END AS rfm_segment
        FROM rfm_scores
    )
    SELECT
        COUNT(DISTINCT user_id) AS total_classified_users,
        COUNT(CASE WHEN rfm_segment IS NULL THEN 1 END) AS null_segments,
        COUNT(DISTINCT rfm_segment) AS distinct_segments
    FROM rfm_segments;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        classified, null_segs, distinct_segs = cur.fetchone()

    # Total ordering customers
    assert classified == 12494
    assert null_segs == 0
    assert distinct_segs == 7


def test_cohort_retention_bounds(db_conn):
    """Verify monthly customer retention rates are bounded between 0% and 100%."""
    sql = """
    WITH cohort_sizes AS (
        SELECT signup_cohort_month, COUNT(user_id) AS cohort_size
        FROM analytics.dim_users
        GROUP BY signup_cohort_month
    ),
    cohort_monthly_orders AS (
        SELECT
            u.signup_cohort_month,
            (EXTRACT(YEAR FROM o.order_timestamp) - EXTRACT(YEAR FROM u.signup_timestamp)) * 12 +
            (EXTRACT(MONTH FROM o.order_timestamp) - EXTRACT(MONTH FROM u.signup_timestamp)) AS month_number,
            COUNT(DISTINCT o.user_id) AS active_ordering_users
        FROM analytics.dim_users u
        JOIN analytics.fct_orders o ON u.user_id = o.user_id
        GROUP BY u.signup_cohort_month, month_number
    )
    SELECT
        MIN(m.active_ordering_users::NUMERIC / c.cohort_size * 100) AS min_retention_pct,
        MAX(m.active_ordering_users::NUMERIC / c.cohort_size * 100) AS max_retention_pct,
        COUNT(*) AS total_cohort_cells
    FROM cohort_sizes c
    JOIN cohort_monthly_orders m ON c.signup_cohort_month = m.signup_cohort_month;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        min_ret, max_ret, total_cells = cur.fetchone()

    assert min_ret >= decimal.Decimal("0.0")
    assert max_ret <= decimal.Decimal("100.0")
    assert total_cells == 78  # 12 cohorts with 12, 11, ..., 1 cells: 12*13/2 = 78


def test_experiment_sample_sizes_and_srm(db_conn):
    """Verify that A/B test experiments have valid sample sizes and pass SRM checks."""
    sql = """
    SELECT
        experiment_id,
        COUNT(DISTINCT user_id) FILTER (WHERE variant = 'control') AS n_c,
        COUNT(DISTINCT user_id) FILTER (WHERE variant = 'treatment') AS n_t,
        COUNT(assignment_id) AS total_assignments,
        COUNT(DISTINCT user_id) AS distinct_users
    FROM analytics.fct_experiment_assignments
    GROUP BY experiment_id;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    for exp_id, n_c, n_t, total_assign, dist_users in rows:
        assert total_assign == dist_users, f"Duplicate assignment detected for {exp_id}"
        # Split should be close to 50/50 (within 1.5% tolerance)
        total = n_c + n_t
        control_ratio = n_c / total
        assert 0.485 <= control_ratio <= 0.515, f"SRM violation in {exp_id}: control ratio is {control_ratio}"


def test_empty_period_and_zero_division_safety(db_conn):
    """Verify that queries protect against division by zero when filtering for empty periods."""
    sql = """
    SELECT
        COUNT(order_id) AS order_count,
        ROUND(COALESCE(SUM(subtotal_amount), 0) / NULLIF(COUNT(order_id), 0), 2) AS safe_aov,
        ROUND(COALESCE(SUM(platform_commission), 0) / NULLIF(SUM(subtotal_amount), 0) * 100, 2) AS safe_take_rate
    FROM analytics.fct_orders
    WHERE order_date = '2099-01-01';
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        count, aov, take_rate = cur.fetchone()

    assert count == 0
    assert aov is None
    assert take_rate is None


def test_experiment_hypothesis_testing_rigor(db_conn):
    """Verify Query 6.3 two-proportion z-test and p-values against an independent, trusted scipy calculation."""
    from scipy import stats
    import math

    # Read and execute Query 6.3 directly from 06_experimentation_ab_testing.sql
    sql_file = settings.SQL_DIR / "analysis" / "06_experimentation_ab_testing.sql"
    content = sql_file.read_text(encoding="utf-8")
    queries = [q.strip() for q in content.split(";") if "z_statistic" in q.lower()]
    query_6_3 = queries[0]  # The query containing z_statistic calculation

    with db_conn.cursor() as cur:
        cur.execute(query_6_3)
        rows = cur.fetchall()

    assert len(rows) == 2, "Expected 2 experiments in Query 6.3"

    for row in rows:
        (
            exp_id, n_c, n_t, x_c, x_t,
            p_c_pct, p_t_pct, abs_diff, rel_uplift,
            z_score, p_val, decision, disclaimer
        ) = row

        # 1. P-value boundary guarantee
        assert 0.0 <= float(p_val) <= 1.0, f"Invalid p-value for {exp_id}: {p_val}"

        # 2. Independent reference calculation
        p_c_ref = x_c / n_c
        p_t_ref = x_t / n_t
        p_pool_ref = (x_c + x_t) / (n_c + n_t)
        se_ref = math.sqrt(p_pool_ref * (1 - p_pool_ref) * (1 / n_c + 1 / n_t))
        z_ref = (p_t_ref - p_c_ref) / se_ref
        p_val_ref = 2.0 * stats.norm.sf(abs(z_ref))

        # 3. Sign consistency
        assert (float(z_score) < 0) == (p_t_ref < p_c_ref), f"Z sign mismatch in {exp_id}"

        # 4. Accuracy against trusted scipy reference
        assert abs(float(z_score) - z_ref) < 0.005, f"Z-score discrepancy for {exp_id}: DB={z_score}, Ref={z_ref}"
        assert abs(float(p_val) - p_val_ref) < 0.005, f"P-value discrepancy for {exp_id}: DB={p_val}, Ref={p_val_ref}"

        # 5. Significance decision follows alpha = 0.05 threshold
        if abs(z_ref) >= 1.96:
            assert "REJECT H0" in decision
        else:
            assert "FAIL TO REJECT H0" in decision


def test_hypothesis_test_mathematical_edge_cases(db_conn):
    """Test hypothesis testing formula behavior on zero-difference and extreme-difference cases."""
    sql = """
    WITH synthetic_cases(case_name, n_c, n_t, x_c, x_t) AS (
        VALUES
            ('zero_diff', 1000, 1000, 500, 500),
            ('large_positive', 1000, 1000, 400, 600),
            ('large_negative', 1000, 1000, 600, 400)
    ),
    stats AS (
        SELECT
            case_name, n_c, n_t, x_c, x_t,
            (x_c::NUMERIC / n_c) AS p_c,
            (x_t::NUMERIC / n_t) AS p_t,
            ((x_c + x_t)::NUMERIC / (n_c + n_t)) AS p_pool
        FROM synthetic_cases
    ),
    z_calc AS (
        SELECT
            *,
            ((p_t - p_c) / NULLIF(SQRT(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t)), 0)) AS z_statistic
        FROM stats
    )
    SELECT
        case_name,
        ROUND(z_statistic::NUMERIC, 3) AS z_score,
        ROUND(
            LEAST(1.0, GREATEST(0.0,
                (1.0 - SQRT(GREATEST(0.0, 1.0 - EXP(
                    -(POWER(z_statistic, 2) / 2.0) * ((4.0 / PI() + 0.147 * (POWER(z_statistic, 2) / 2.0)) / (1.0 + 0.147 * (POWER(z_statistic, 2) / 2.0)))
                ))))
            ))::NUMERIC, 4
        ) AS two_tailed_p_value,
        CASE
            WHEN ABS(z_statistic) >= 1.96 THEN 'REJECT'
            ELSE 'FAIL_TO_REJECT'
        END AS decision
    FROM z_calc
    ORDER BY case_name;
    """
    with db_conn.cursor() as cur:
        cur.execute(sql)
        results = {row[0]: row for row in cur.fetchall()}

    # Case 1: Zero difference
    z_zero, p_zero, dec_zero = results["zero_diff"][1], results["zero_diff"][2], results["zero_diff"][3]
    assert float(z_zero) == 0.0
    assert float(p_zero) == 1.0000
    assert dec_zero == "FAIL_TO_REJECT"

    # Case 2: Large positive difference (+20%)
    z_pos, p_pos, dec_pos = results["large_positive"][1], results["large_positive"][2], results["large_positive"][3]
    assert float(z_pos) > 8.0
    assert float(p_pos) == 0.0000
    assert dec_pos == "REJECT"

    # Case 3: Large negative difference (-20%)
    z_neg, p_neg, dec_neg = results["large_negative"][1], results["large_negative"][2], results["large_negative"][3]
    assert float(z_neg) < -8.0
    assert float(p_neg) == 0.0000
    assert dec_neg == "REJECT"
