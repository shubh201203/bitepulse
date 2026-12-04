-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Delivery Operations & Fulfillment Diagnostics
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: Courier transit times, SLA percentiles, peak meal hours, and cancellation drivers.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 5.1: Courier Delivery Transit Time SLA Distribution
-- Business Purpose: Measure delivery fulfillment SLAs and percentile distributions.
-- Excludes cancelled orders where transit duration is not applicable.
-- ----------------------------------------------------------------------------
WITH fulfilled_orders AS (
    SELECT
        order_id,
        city,
        delivery_time_minutes,
        CASE
            WHEN delivery_time_minutes <= 30 THEN '1. Express (<= 30 mins)'
            WHEN delivery_time_minutes BETWEEN 31 AND 45 THEN '2. Standard (31-45 mins)'
            WHEN delivery_time_minutes BETWEEN 46 AND 60 THEN '3. Moderate Delay (46-60 mins)'
            ELSE '4. Severe Delay (> 60 mins)'
        END AS delivery_sla_tier
    FROM analytics.fct_orders o
    JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id
    WHERE delivery_time_minutes IS NOT NULL
)
SELECT
    COUNT(order_id) AS total_fulfilled_orders,
    MIN(delivery_time_minutes) AS min_delivery_mins,
    ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY delivery_time_minutes)::NUMERIC, 1) AS p25_delivery_mins,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY delivery_time_minutes)::NUMERIC, 1) AS median_delivery_mins,
    ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY delivery_time_minutes)::NUMERIC, 1) AS p75_delivery_mins,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY delivery_time_minutes)::NUMERIC, 1) AS p95_delivery_mins,
    MAX(delivery_time_minutes) AS max_delivery_mins,
    ROUND(AVG(delivery_time_minutes)::NUMERIC, 2) AS avg_delivery_mins,
    
    -- SLA Compliance Rates
    ROUND(COUNT(order_id) FILTER (WHERE delivery_time_minutes <= 45)::NUMERIC / COUNT(order_id) * 100, 2) AS sla_under_45m_compliance_pct,
    ROUND(COUNT(order_id) FILTER (WHERE delivery_time_minutes > 60)::NUMERIC / COUNT(order_id) * 100, 2) AS extreme_delay_pct
FROM fulfilled_orders;


-- ----------------------------------------------------------------------------
-- Query 5.2: City & Meal Peak Hour Fulfillment Performance
-- Business Purpose: Operational throughput and delivery speed during peak meal periods.
-- Meal time classifications:
-- - Breakfast / Morning: 07:00 - 10:59
-- - Lunch Peak: 12:00 - 14:59
-- - Snack / Afternoon: 15:00 - 18:59
-- - Dinner Peak: 19:00 - 22:59
-- - Late Night: 23:00 - 06:59
-- ----------------------------------------------------------------------------
WITH orders_with_meal_slot AS (
    SELECT
        o.order_id,
        r.city,
        o.order_hour,
        CASE
            WHEN o.order_hour BETWEEN 7 AND 10 THEN 'Breakfast (07-10h)'
            WHEN o.order_hour BETWEEN 12 AND 14 THEN 'Lunch Peak (12-14h)'
            WHEN o.order_hour BETWEEN 15 AND 18 THEN 'Afternoon Snack (15-18h)'
            WHEN o.order_hour BETWEEN 19 AND 22 THEN 'Dinner Peak (19-22h)'
            ELSE 'Late Night / Off-Peak'
        END AS meal_slot,
        o.order_status,
        o.delivery_time_minutes,
        o.subtotal_amount
    FROM analytics.fct_orders o
    JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id
)
SELECT
    city,
    meal_slot,
    COUNT(order_id) AS total_placed_orders,
    COUNT(order_id) FILTER (WHERE order_status = 'delivered') AS delivered_orders,
    ROUND(
        COUNT(order_id) FILTER (WHERE order_status = 'delivered')::NUMERIC / 
        NULLIF(COUNT(order_id), 0) * 100, 2
    ) AS fulfillment_rate_pct,
    ROUND(AVG(delivery_time_minutes) FILTER (WHERE delivery_time_minutes IS NOT NULL)::NUMERIC, 1) AS avg_delivery_minutes,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY delivery_time_minutes)::NUMERIC, 1) AS median_delivery_minutes,
    ROUND(SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered'), 2) AS delivered_gmv
FROM orders_with_meal_slot
GROUP BY city, meal_slot
ORDER BY city, total_placed_orders DESC;


-- ----------------------------------------------------------------------------
-- Query 5.3: Cancellation & Refund Operational Diagnostics
-- Business Purpose: Identify root drivers of order drop-off and merchant kitchen friction.
-- ----------------------------------------------------------------------------
SELECT
    r.city,
    r.cuisine_type,
    COUNT(o.order_id) AS total_orders,
    COUNT(o.order_id) FILTER (WHERE o.order_status = 'cancelled_by_user') AS user_cancelled,
    COUNT(o.order_id) FILTER (WHERE o.order_status = 'cancelled_by_restaurant') AS kitchen_rejected,
    COUNT(o.order_id) FILTER (WHERE o.order_status = 'refunded') AS post_delivery_refunds,
    ROUND(
        COUNT(o.order_id) FILTER (WHERE o.order_status LIKE 'cancelled%' OR o.order_status = 'refunded')::NUMERIC / 
        NULLIF(COUNT(o.order_id), 0) * 100, 2
    ) AS total_failure_rate_pct,
    ROUND(
        SUM(o.subtotal_amount) FILTER (WHERE o.order_status LIKE 'cancelled%' OR o.order_status = 'refunded'), 2
    ) AS lost_gross_demand_inr
FROM analytics.fct_orders o
JOIN analytics.dim_restaurants r ON o.restaurant_id = r.restaurant_id
GROUP BY r.city, r.cuisine_type
HAVING COUNT(o.order_id) >= 500
ORDER BY total_failure_rate_pct DESC;
