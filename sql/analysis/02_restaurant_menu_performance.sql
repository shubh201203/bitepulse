-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Restaurant & Menu Item Performance
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: Merchant volume, GMV, take-rates, cuisine clusters, and menu dish rankings.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 2.1: Top & Bottom Performing Restaurant Partners
-- Business Purpose: Identify top revenue generators and merchant partner take-rates.
-- ----------------------------------------------------------------------------
WITH restaurant_metrics AS (
    SELECT
        r.restaurant_id,
        r.restaurant_name,
        r.city,
        r.cuisine_type,
        r.pricing_tier,
        r.commission_rate,
        r.average_rating,
        r.is_active,
        
        COUNT(o.order_id) AS total_placed_orders,
        COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders,
        COUNT(o.order_id) FILTER (WHERE o.order_status LIKE 'cancelled%') AS cancelled_orders,
        
        ROUND(COALESCE(SUM(o.subtotal_amount), 0), 2) AS placed_gross_subtotal,
        ROUND(COALESCE(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 0), 2) AS delivered_gmv,
        ROUND(COALESCE(SUM(o.platform_commission), 0), 2) AS platform_commission_earned
    FROM analytics.dim_restaurants r
    LEFT JOIN analytics.fct_orders o ON r.restaurant_id = o.restaurant_id
    GROUP BY
        r.restaurant_id, r.restaurant_name, r.city, r.cuisine_type,
        r.pricing_tier, r.commission_rate, r.average_rating, r.is_active
),
ranked_restaurants AS (
    SELECT
        *,
        ROUND(delivered_gmv / NULLIF(delivered_orders, 0), 2) AS merchant_aov,
        ROUND(cancelled_orders::NUMERIC / NULLIF(total_placed_orders, 0) * 100, 2) AS merchant_cancellation_rate_pct,
        ROUND(platform_commission_earned / NULLIF(SUM(platform_commission_earned) OVER (), 0) * 100, 2) AS commission_contribution_pct,
        DENSE_RANK() OVER (ORDER BY delivered_gmv DESC, restaurant_id ASC) AS rank_by_gmv
    FROM restaurant_metrics
)
SELECT
    rank_by_gmv,
    restaurant_id,
    restaurant_name,
    city,
    cuisine_type,
    pricing_tier,
    average_rating,
    is_active,
    total_placed_orders,
    delivered_orders,
    delivered_gmv,
    merchant_aov,
    platform_commission_earned,
    commission_contribution_pct,
    merchant_cancellation_rate_pct
FROM ranked_restaurants
ORDER BY rank_by_gmv ASC
LIMIT 20;


-- ----------------------------------------------------------------------------
-- Query 2.2: Cuisine & Metro Market Aggregation
-- Business Purpose: Macro culinary category performance across operating cities.
-- ----------------------------------------------------------------------------
SELECT
    r.city,
    r.cuisine_type,
    COUNT(DISTINCT r.restaurant_id) AS merchant_count,
    COUNT(o.order_id) AS placed_orders,
    COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders,
    ROUND(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 2) AS delivered_gmv,
    ROUND(SUM(o.platform_commission), 2) AS platform_commission,
    ROUND(
        SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered') / 
        NULLIF(COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered'), 0), 2
    ) AS cuisine_aov,
    ROUND(AVG(r.average_rating), 2) AS avg_merchant_rating
FROM analytics.dim_restaurants r
JOIN analytics.fct_orders o ON r.restaurant_id = o.restaurant_id
GROUP BY r.city, r.cuisine_type
ORDER BY delivered_gmv DESC;


-- ----------------------------------------------------------------------------
-- Query 2.3: Menu Item Performance & Rankings by Category
-- Business Purpose: Identify signature dishes, units sold, and category contribution.
-- Prevents fan-out by aggregating order items with their parent order status.
-- ----------------------------------------------------------------------------
WITH item_sales AS (
    SELECT
        m.item_id,
        m.item_name,
        m.item_category,
        m.price AS catalog_price,
        m.is_vegetarian,
        r.restaurant_name,
        r.cuisine_type,
        r.city,
        
        -- Volume and revenue aggregations
        SUM(oi.quantity) AS total_units_ordered,
        SUM(oi.quantity) FILTER (WHERE o.order_status = 'delivered') AS delivered_units_sold,
        ROUND(SUM(oi.item_subtotal), 2) AS placed_item_subtotal,
        ROUND(SUM(oi.item_subtotal) FILTER (WHERE o.order_status = 'delivered'), 2) AS delivered_item_revenue
    FROM analytics.dim_menu_items m
    JOIN analytics.dim_restaurants r ON m.restaurant_id = r.restaurant_id
    JOIN analytics.fct_order_items oi ON m.item_id = oi.item_id
    JOIN analytics.fct_orders o ON oi.order_id = o.order_id
    GROUP BY
        m.item_id, m.item_name, m.item_category, m.price,
        m.is_vegetarian, r.restaurant_name, r.cuisine_type, r.city
)
SELECT
    item_category,
    DENSE_RANK() OVER (PARTITION BY item_category ORDER BY delivered_item_revenue DESC, item_id ASC) AS category_rank,
    item_id,
    item_name,
    restaurant_name,
    cuisine_type,
    city,
    catalog_price,
    is_vegetarian,
    total_units_ordered,
    delivered_units_sold,
    delivered_item_revenue
FROM item_sales
ORDER BY item_category, category_rank ASC;
