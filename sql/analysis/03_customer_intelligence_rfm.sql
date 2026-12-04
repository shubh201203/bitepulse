-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Customer Intelligence, RFM Segmentation & Cohort Retention
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: New vs. repeat buyer economics, RFM segmentation, and monthly retention matrix.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 3.1: Acquisition Channel & Device Economics
-- Business Purpose: Marketing channel ROI, user volume, and customer value.
-- ----------------------------------------------------------------------------
SELECT
    u.acquisition_channel,
    u.device_family,
    COUNT(DISTINCT u.user_id) AS total_registered_users,
    COUNT(DISTINCT o.user_id) AS transacting_users,
    ROUND(COUNT(DISTINCT o.user_id)::NUMERIC / COUNT(DISTINCT u.user_id) * 100, 2) AS user_activation_rate_pct,
    COUNT(o.order_id) AS total_orders_placed,
    COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders,
    ROUND(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 2) AS total_delivered_gmv,
    ROUND(
        SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered') / 
        NULLIF(COUNT(DISTINCT o.user_id), 0), 2
    ) AS delivered_revenue_per_transacting_user
FROM analytics.dim_users u
LEFT JOIN analytics.fct_orders o ON u.user_id = o.user_id
GROUP BY u.acquisition_channel, u.device_family
ORDER BY total_delivered_gmv DESC NULLS LAST;


-- ----------------------------------------------------------------------------
-- Query 3.2: Customer Order Frequency Distribution
-- Business Purpose: Distribution of customer loyalty (single vs. repeat ordering).
-- ----------------------------------------------------------------------------
WITH user_order_counts AS (
    SELECT
        u.user_id,
        COUNT(o.order_id) AS lifetime_placed_orders,
        COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') AS lifetime_delivered_orders,
        COALESCE(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 0) AS lifetime_delivered_spend
    FROM analytics.dim_users u
    LEFT JOIN analytics.fct_orders o ON u.user_id = o.user_id
    GROUP BY u.user_id
),
binned_users AS (
    SELECT
        user_id,
        lifetime_placed_orders,
        lifetime_delivered_orders,
        lifetime_delivered_spend,
        CASE
            WHEN lifetime_placed_orders = 0 THEN '0 orders (Non-Purchaser)'
            WHEN lifetime_placed_orders = 1 THEN '1 order (Single-Purchase)'
            WHEN lifetime_placed_orders = 2 THEN '2 orders (Early Repeat)'
            WHEN lifetime_placed_orders BETWEEN 3 AND 5 THEN '3-5 orders (Regular)'
            WHEN lifetime_placed_orders BETWEEN 6 AND 10 THEN '6-10 orders (Loyal)'
            ELSE '11+ orders (Power User)'
        END AS order_frequency_tier
    FROM user_order_counts
)
SELECT
    order_frequency_tier,
    COUNT(user_id) AS user_count,
    ROUND(COUNT(user_id)::NUMERIC / (SELECT COUNT(*) FROM analytics.dim_users) * 100, 2) AS pct_of_registered_base,
    SUM(lifetime_placed_orders) AS total_placed_orders_in_tier,
    ROUND(SUM(lifetime_delivered_spend), 2) AS total_delivered_spend_in_tier,
    ROUND(AVG(lifetime_delivered_spend), 2) AS avg_spend_per_user_in_tier
FROM binned_users
GROUP BY order_frequency_tier
ORDER BY MIN(lifetime_placed_orders) ASC;


-- ----------------------------------------------------------------------------
-- Query 3.3: Customer RFM Segmentation Model
-- Business Purpose: Quintile-based Recency, Frequency, and Monetary scoring.
-- Evaluation point: 2025-12-31 (Full annual window, qualified on delivered orders).
-- ----------------------------------------------------------------------------
SELECT
    rfm_segment,
    COUNT(user_id) AS customer_count,
    ROUND(COUNT(user_id)::NUMERIC / (SELECT COUNT(*) FROM analytics.agg_customer_rfm WHERE rfm_segment <> 'Unclassified (No Delivered Orders)') * 100, 2) AS pct_of_ordering_customers,
    ROUND(AVG(recency_days)::NUMERIC, 1) AS avg_recency_days,
    ROUND(AVG(frequency)::NUMERIC, 2) AS avg_order_frequency,
    ROUND(AVG(monetary_value)::NUMERIC, 2) AS avg_customer_spend,
    ROUND(SUM(monetary_value)::NUMERIC, 2) AS total_segment_monetary_spend
FROM analytics.agg_customer_rfm
WHERE rfm_segment <> 'Unclassified (No Delivered Orders)'
GROUP BY rfm_segment
ORDER BY total_segment_monetary_spend DESC;


-- ----------------------------------------------------------------------------
-- Query 3.4: Monthly Customer Retention Cohort Matrix
-- Business Purpose: Measure repeat purchasing by acquisition cohort month (M0 to M11).
-- ----------------------------------------------------------------------------
SELECT
    cohort_month AS signup_cohort_month,
    cohort_size,
    cohort_age_months AS elapsed_months,
    retained_users AS active_ordering_users,
    retention_rate_pct
FROM analytics.v_customer_cohort_retention
ORDER BY cohort_month ASC, cohort_age_months ASC;


-- ----------------------------------------------------------------------------
-- Query 3.5: Monthly Repeat Purchase Trend (Delivered Orders Only)
-- Business Purpose: Count distinct customers in each calendar month whose
-- delivered order is a repeat purchase (>= 2 cumulative delivered orders
-- through month-end), alongside in-month >= 2 delivered customers.
-- ----------------------------------------------------------------------------
WITH monthly_calendar AS (
    SELECT DISTINCT
        TO_CHAR(order_date, 'YYYY-MM') AS year_month,
        MAX(order_date) AS month_end_date
    FROM analytics.fct_orders
    GROUP BY TO_CHAR(order_date, 'YYYY-MM')
),
delivered_orders AS (
    SELECT
        user_id,
        order_id,
        order_date,
        order_timestamp,
        TO_CHAR(order_date, 'YYYY-MM') AS year_month
    FROM analytics.fct_orders
    WHERE order_status = 'delivered'
),
user_first_delivered AS (
    SELECT
        user_id,
        MIN(order_timestamp) AS first_delivered_ts
    FROM delivered_orders
    GROUP BY user_id
),
in_month_counts AS (
    SELECT
        year_month,
        user_id,
        COUNT(order_id) AS delivered_orders_in_month
    FROM delivered_orders
    GROUP BY year_month, user_id
)
SELECT
    mc.year_month,
    COUNT(DISTINCT d.user_id) AS active_delivered_customers,
    COUNT(DISTINCT d.user_id) FILTER (
        WHERE d.order_timestamp > ufd.first_delivered_ts
    ) AS monthly_repeat_customers,
    COUNT(DISTINCT imc.user_id) FILTER (
        WHERE imc.delivered_orders_in_month >= 2
    ) AS in_month_multi_delivered_customers,
    ROUND(
        COUNT(DISTINCT d.user_id) FILTER (WHERE d.order_timestamp > ufd.first_delivered_ts)::NUMERIC /
        NULLIF(COUNT(DISTINCT d.user_id), 0) * 100,
        2
    ) AS monthly_repeat_rate_pct
FROM monthly_calendar mc
JOIN delivered_orders d ON d.year_month = mc.year_month
JOIN user_first_delivered ufd ON d.user_id = ufd.user_id
LEFT JOIN in_month_counts imc ON d.year_month = imc.year_month AND d.user_id = imc.user_id
GROUP BY mc.year_month
ORDER BY mc.year_month ASC;
