-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Funnel & Session Conversion Analytics
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: Traffic acquisition, behavioral clickstream progression, and drop-off analysis.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 4.1: Overall Traffic Acquisition & Platform Engagement
-- Business Purpose: Platform and traffic channel session counts, duration, and bounce rate.
-- ----------------------------------------------------------------------------
SELECT
    platform,
    referrer_medium,
    COUNT(session_id) AS total_sessions,
    COUNT(session_id) FILTER (WHERE is_bounce) AS bounce_sessions,
    ROUND(
        COUNT(session_id) FILTER (WHERE is_bounce)::NUMERIC / 
        NULLIF(COUNT(session_id), 0) * 100, 2
    ) AS bounce_rate_pct,
    ROUND(AVG(duration_seconds)::NUMERIC, 1) AS avg_duration_seconds,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY duration_seconds)::NUMERIC, 1) AS median_duration_seconds
FROM analytics.fct_sessions
GROUP BY platform, referrer_medium
ORDER BY total_sessions DESC;


-- ----------------------------------------------------------------------------
-- Query 4.2: Behavioral Clickstream Conversion Funnel
-- Business Purpose: Measure session-level progression through the full purchase funnel.
-- Pre-aggregates events by session_id to completely avoid join fan-out.
-- ----------------------------------------------------------------------------
WITH session_event_flags AS (
    SELECT
        session_id,
        BOOL_OR(event_type = 'app_open') AS has_app_open,
        BOOL_OR(event_type = 'view_restaurant') AS has_view_restaurant,
        BOOL_OR(event_type = 'search_restaurant') AS has_search_restaurant,
        BOOL_OR(event_type = 'view_menu_item') AS has_view_menu_item,
        BOOL_OR(event_type = 'add_to_cart') AS has_add_to_cart,
        BOOL_OR(event_type = 'initiate_checkout') AS has_initiate_checkout,
        BOOL_OR(event_type = 'order_confirmed') AS has_order_confirmed
    FROM analytics.fct_events
    GROUP BY session_id
),
funnel_counts AS (
    SELECT
        COUNT(s.session_id) AS stage_0_total_sessions,
        COUNT(s.session_id) FILTER (WHERE ef.has_app_open) AS stage_1_app_open,
        COUNT(s.session_id) FILTER (WHERE ef.has_view_restaurant) AS stage_2_view_restaurant,
        COUNT(s.session_id) FILTER (WHERE ef.has_view_menu_item) AS stage_3_view_menu_item,
        COUNT(s.session_id) FILTER (WHERE ef.has_add_to_cart) AS stage_4_add_to_cart,
        COUNT(s.session_id) FILTER (WHERE ef.has_initiate_checkout) AS stage_5_initiate_checkout,
        COUNT(s.session_id) FILTER (WHERE ef.has_order_confirmed) AS stage_6_order_confirmed
    FROM analytics.fct_sessions s
    LEFT JOIN session_event_flags ef ON s.session_id = ef.session_id
)
SELECT
    stage_0_total_sessions,
    stage_1_app_open,
    stage_2_view_restaurant,
    stage_3_view_menu_item,
    stage_4_add_to_cart,
    stage_5_initiate_checkout,
    stage_6_order_confirmed,
    
    -- Step-by-Step Conversion Rates
    ROUND(stage_2_view_restaurant::NUMERIC / NULLIF(stage_1_app_open, 0) * 100, 2) AS app_open_to_view_rest_pct,
    ROUND(stage_3_view_menu_item::NUMERIC / NULLIF(stage_2_view_restaurant, 0) * 100, 2) AS view_rest_to_view_item_pct,
    ROUND(stage_4_add_to_cart::NUMERIC / NULLIF(stage_3_view_menu_item, 0) * 100, 2) AS view_item_to_cart_pct,
    ROUND(stage_5_initiate_checkout::NUMERIC / NULLIF(stage_4_add_to_cart, 0) * 100, 2) AS cart_to_checkout_pct,
    ROUND(stage_6_order_confirmed::NUMERIC / NULLIF(stage_5_initiate_checkout, 0) * 100, 2) AS checkout_to_order_pct,
    
    -- Macro Conversion Rates
    ROUND(stage_6_order_confirmed::NUMERIC / NULLIF(stage_0_total_sessions, 0) * 100, 2) AS overall_session_conversion_pct,
    ROUND((stage_5_initiate_checkout - stage_6_order_confirmed)::NUMERIC / NULLIF(stage_5_initiate_checkout, 0) * 100, 2) AS checkout_abandonment_rate_pct
FROM funnel_counts;


-- ----------------------------------------------------------------------------
-- Query 4.3: Session-to-Order Conversion Attribution by Acquisition Channel
-- Business Purpose: Inbound referrer conversion efficiency and monetized value per session.
-- ----------------------------------------------------------------------------
SELECT
    s.referrer_medium,
    s.platform,
    COUNT(s.session_id) AS session_count,
    COUNT(o.order_id) AS converted_order_count,
    ROUND(COUNT(o.order_id)::NUMERIC / NULLIF(COUNT(s.session_id), 0) * 100, 2) AS session_conversion_rate_pct,
    ROUND(COALESCE(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 0), 2) AS delivered_gmv_generated,
    ROUND(
        COALESCE(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 0) / 
        NULLIF(COUNT(s.session_id), 0), 2
    ) AS delivered_gmv_per_session
FROM analytics.fct_sessions s
LEFT JOIN analytics.fct_orders o ON s.session_id = o.session_id
GROUP BY s.referrer_medium, s.platform
ORDER BY session_count DESC;


-- ----------------------------------------------------------------------------
-- Query 4.4: Daily Telemetry Event Volumes by Action Type
-- Business Purpose: Monitor event pipeline throughput and telemetry patterns.
-- ----------------------------------------------------------------------------
SELECT
    event_date,
    event_type,
    COUNT(event_id) AS total_events,
    COUNT(DISTINCT session_id) AS distinct_sessions_involved,
    COUNT(DISTINCT user_id) AS distinct_users_involved
FROM analytics.fct_events
GROUP BY event_date, event_type
ORDER BY event_date ASC, total_events DESC;


-- ----------------------------------------------------------------------------
-- Query 4.5: Sequential Conversion Funnel (Validated 7-Stage Clickstream)
-- Business Purpose: Stage-by-stage session drop-off from App Open to Order Confirmed.
-- ----------------------------------------------------------------------------
SELECT
    stage_order,
    stage_name,
    event_type,
    distinct_sessions,
    non_sequential_sessions,
    total_events,
    conversion_from_app_open_pct,
    step_conversion_pct,
    step_drop_off_pct
FROM analytics.agg_conversion_funnel
ORDER BY stage_order ASC;

