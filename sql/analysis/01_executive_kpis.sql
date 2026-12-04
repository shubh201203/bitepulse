-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Executive Business Performance & Unit Economics
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: Core top-line metrics, monthly trends, fulfillment rates, and unit economics.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 1.1: Annual Executive KPI Summary
-- Business Purpose: Overall top-line performance dashboard for 2025.
-- Distinguishes gross placed demand from realized GMV and platform commission.
-- ----------------------------------------------------------------------------
WITH order_aggregates AS (
    SELECT
        COUNT(order_id) AS total_placed_orders,
        COUNT(order_id) FILTER (WHERE order_status = 'delivered') AS total_delivered_orders,
        COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_user') AS user_cancelled_orders,
        COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_restaurant') AS restaurant_cancelled_orders,
        COUNT(order_id) FILTER (WHERE order_status = 'refunded') AS refunded_orders,
        
        -- Monetary Aggregations (Paise-level precision via NUMERIC)
        SUM(subtotal_amount) AS placed_gross_subtotal,
        SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered') AS delivered_revenue_gmv,
        SUM(delivery_fee) AS total_delivery_fees,
        SUM(discount_amount) AS total_discount_deductions,
        SUM(tip_amount) AS total_courier_tips,
        SUM(total_amount) AS customer_billed_total,
        SUM(platform_commission) AS platform_commission_revenue
    FROM analytics.fct_orders
)
SELECT
    total_placed_orders,
    total_delivered_orders,
    user_cancelled_orders,
    restaurant_cancelled_orders,
    refunded_orders,
    
    -- Fulfillment & Defect Rates
    ROUND(total_delivered_orders::NUMERIC / NULLIF(total_placed_orders, 0) * 100, 2) AS fulfillment_rate_pct,
    ROUND(user_cancelled_orders::NUMERIC / NULLIF(total_placed_orders, 0) * 100, 2) AS user_cancellation_rate_pct,
    ROUND(restaurant_cancelled_orders::NUMERIC / NULLIF(total_placed_orders, 0) * 100, 2) AS restaurant_cancellation_rate_pct,
    ROUND(refunded_orders::NUMERIC / NULLIF(total_placed_orders, 0) * 100, 2) AS refund_rate_pct,
    
    -- Financial Totals
    placed_gross_subtotal,
    delivered_revenue_gmv,
    total_delivery_fees,
    total_discount_deductions,
    total_courier_tips,
    customer_billed_total,
    platform_commission_revenue,
    
    -- Unit Economics
    ROUND(delivered_revenue_gmv / NULLIF(total_delivered_orders, 0), 2) AS average_order_value_aov,
    ROUND(platform_commission_revenue / NULLIF(delivered_revenue_gmv, 0) * 100, 2) AS effective_take_rate_pct,
    ROUND(customer_billed_total / NULLIF(total_placed_orders, 0), 2) AS avg_customer_spend_per_order
FROM order_aggregates;


-- ----------------------------------------------------------------------------
-- Query 1.2: Monthly Executive Performance Trend
-- Business Purpose: Month-over-month trajectory of demand, GMV, AOV, and defect rates.
-- ----------------------------------------------------------------------------
SELECT
    order_month,
    COUNT(order_id) AS placed_orders,
    COUNT(order_id) FILTER (WHERE order_status = 'delivered') AS delivered_orders,
    ROUND(SUM(subtotal_amount), 2) AS placed_subtotal,
    ROUND(SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered'), 2) AS delivered_gmv,
    ROUND(SUM(platform_commission), 2) AS platform_commission,
    ROUND(SUM(total_amount), 2) AS customer_billed,
    
    -- Monthly Unit Economics
    ROUND(
        SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered') / 
        NULLIF(COUNT(order_id) FILTER (WHERE order_status = 'delivered'), 0), 2
    ) AS monthly_aov,
    
    -- Monthly Defect Rate
    ROUND(
        COUNT(order_id) FILTER (WHERE order_status IN ('cancelled_by_user', 'cancelled_by_restaurant', 'refunded'))::NUMERIC / 
        NULLIF(COUNT(order_id), 0) * 100, 2
    ) AS defect_rate_pct
FROM analytics.fct_orders
GROUP BY order_month
ORDER BY order_month ASC;


-- ----------------------------------------------------------------------------
-- Query 1.3: Terminal Order Status & Payment Instrument Breakdown
-- Business Purpose: Cross-tabulation of payment methods against order outcomes.
-- ----------------------------------------------------------------------------
SELECT
    payment_method,
    COUNT(order_id) AS total_orders,
    COUNT(order_id) FILTER (WHERE order_status = 'delivered') AS delivered_orders,
    COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_user') AS cancelled_by_user,
    COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_restaurant') AS cancelled_by_restaurant,
    COUNT(order_id) FILTER (WHERE order_status = 'refunded') AS refunded_orders,
    ROUND(SUM(total_amount), 2) AS total_amount_billed,
    ROUND(SUM(total_amount) FILTER (WHERE order_status = 'delivered'), 2) AS delivered_amount_billed,
    ROUND(COUNT(order_id) FILTER (WHERE order_status = 'delivered')::NUMERIC / COUNT(order_id) * 100, 2) AS success_rate_pct
FROM analytics.fct_orders
GROUP BY payment_method
ORDER BY total_orders DESC;
