-- ============================================================================
-- BitePulse — Food Delivery Product Analytics Warehouse Schema
-- Target Engine: PostgreSQL 14+ (Compatible with PostgreSQL 18)
-- Schema: analytics
-- Timezone Convention: Indian Standard Time (IST / UTC+05:30) stored as TIMESTAMP WITHOUT TIME ZONE
-- Monetary Convention: NUMERIC(10,2) representing exact INR paise precision
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS analytics;
SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- 1. dim_users
-- Grain: 1 row per registered customer
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_users (
    user_id                 VARCHAR(10) PRIMARY KEY,
    signup_timestamp        TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    signup_date             DATE NOT NULL,
    signup_cohort_month     VARCHAR(7) NOT NULL,
    acquisition_channel     VARCHAR(50) NOT NULL,
    city                    VARCHAR(50) NOT NULL,
    device_family           VARCHAR(20) NOT NULL,

    CONSTRAINT chk_users_channel CHECK (acquisition_channel IN (
        'Organic', 'Google Search', 'Instagram Ads', 'Referral', 'YouTube Promo', 'Partner Affiliate'
    )),
    CONSTRAINT chk_users_city CHECK (city IN (
        'Bengaluru', 'Mumbai', 'Delhi NCR', 'Hyderabad', 'Chennai', 'Kolkata', 'Pune'
    )),
    CONSTRAINT chk_users_device CHECK (device_family IN ('Android', 'iOS', 'Web'))
);

CREATE INDEX IF NOT EXISTS idx_users_signup_cohort ON dim_users (signup_cohort_month);
CREATE INDEX IF NOT EXISTS idx_users_city ON dim_users (city);

-- ----------------------------------------------------------------------------
-- 2. dim_restaurants
-- Grain: 1 row per merchant partner kitchen location
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_restaurants (
    restaurant_id           VARCHAR(10) PRIMARY KEY,
    restaurant_name         VARCHAR(100) NOT NULL,
    city                    VARCHAR(50) NOT NULL,
    cuisine_type            VARCHAR(50) NOT NULL,
    pricing_tier            VARCHAR(5) NOT NULL,
    commission_rate         NUMERIC(4,3) NOT NULL,
    average_rating          NUMERIC(3,2) NOT NULL,
    is_active               BOOLEAN NOT NULL,

    CONSTRAINT chk_restaurants_city CHECK (city IN (
        'Bengaluru', 'Mumbai', 'Delhi NCR', 'Hyderabad', 'Chennai', 'Kolkata', 'Pune'
    )),
    CONSTRAINT chk_restaurants_tier CHECK (pricing_tier IN ('$', '$$', '$$$')),
    CONSTRAINT chk_restaurants_commission CHECK (commission_rate BETWEEN 0.100 AND 0.350),
    CONSTRAINT chk_restaurants_rating CHECK (average_rating BETWEEN 1.00 AND 5.00)
);

CREATE INDEX IF NOT EXISTS idx_restaurants_city_cuisine ON dim_restaurants (city, cuisine_type);

-- ----------------------------------------------------------------------------
-- 3. dim_menu_items
-- Grain: 1 row per dish per restaurant
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_menu_items (
    item_id                 VARCHAR(10) PRIMARY KEY,
    restaurant_id           VARCHAR(10) NOT NULL REFERENCES dim_restaurants(restaurant_id),
    item_name               VARCHAR(100) NOT NULL,
    item_category           VARCHAR(50) NOT NULL,
    price                   NUMERIC(8,2) NOT NULL,
    is_vegetarian           BOOLEAN NOT NULL,

    CONSTRAINT chk_menu_items_category CHECK (item_category IN (
        'Mains', 'Appetizers', 'Beverages', 'Desserts'
    )),
    CONSTRAINT chk_menu_items_price CHECK (price > 0)
);

CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant ON dim_menu_items (restaurant_id);

-- ----------------------------------------------------------------------------
-- 4. fct_sessions
-- Grain: 1 row per browsing / app session
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fct_sessions (
    session_id              VARCHAR(10) PRIMARY KEY,
    user_id                 VARCHAR(10) NOT NULL REFERENCES dim_users(user_id),
    session_start           TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    session_end             TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    session_date            DATE NOT NULL,
    session_hour            SMALLINT NOT NULL,
    duration_seconds        INTEGER NOT NULL,
    platform                VARCHAR(20) NOT NULL,
    referrer_medium         VARCHAR(50) NOT NULL,
    is_bounce               BOOLEAN NOT NULL,

    CONSTRAINT chk_sessions_chrono CHECK (session_start <= session_end),
    CONSTRAINT chk_sessions_hour CHECK (session_hour BETWEEN 0 AND 23),
    CONSTRAINT chk_sessions_platform CHECK (platform IN ('Android', 'iOS', 'Web')),
    CONSTRAINT chk_sessions_referrer CHECK (referrer_medium IN (
        'Direct', 'Push Notification', 'Organic Search', 'Social Media Ad', 'Promotional SMS', 'Email'
    ))
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_start ON fct_sessions (user_id, session_start);
CREATE INDEX IF NOT EXISTS idx_sessions_date ON fct_sessions (session_date);

-- ----------------------------------------------------------------------------
-- 5. fct_orders
-- Grain: 1 row per order placed
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fct_orders (
    order_id                VARCHAR(10) PRIMARY KEY,
    session_id              VARCHAR(10) NOT NULL REFERENCES fct_sessions(session_id),
    user_id                 VARCHAR(10) NOT NULL REFERENCES dim_users(user_id),
    restaurant_id           VARCHAR(10) NOT NULL REFERENCES dim_restaurants(restaurant_id),
    order_timestamp         TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    delivery_timestamp      TIMESTAMP WITHOUT TIME ZONE,
    order_date              DATE NOT NULL,
    order_month             VARCHAR(7) NOT NULL,
    order_hour              SMALLINT NOT NULL,
    order_status            VARCHAR(30) NOT NULL,
    is_delivered            BOOLEAN NOT NULL,
    is_cancelled            BOOLEAN NOT NULL,
    is_refunded             BOOLEAN NOT NULL,
    subtotal_amount         NUMERIC(10,2) NOT NULL,
    delivery_fee            NUMERIC(6,2) NOT NULL,
    discount_amount         NUMERIC(6,2) NOT NULL,
    tip_amount              NUMERIC(6,2) NOT NULL,
    total_amount            NUMERIC(10,2) NOT NULL,
    platform_commission     NUMERIC(10,2) NOT NULL,
    payment_method          VARCHAR(30) NOT NULL,
    delivery_time_minutes   SMALLINT,

    CONSTRAINT chk_orders_status CHECK (order_status IN (
        'delivered', 'cancelled_by_user', 'cancelled_by_restaurant', 'refunded'
    )),
    CONSTRAINT chk_orders_payment CHECK (payment_method IN (
        'UPI', 'Credit Card', 'Debit Card', 'Digital Wallet', 'Cash on Delivery'
    )),
    CONSTRAINT chk_orders_total_math CHECK (
        total_amount = round(subtotal_amount + delivery_fee - discount_amount + tip_amount, 2)
    ),
    CONSTRAINT chk_orders_positive CHECK (total_amount > 0 AND subtotal_amount > 0),
    CONSTRAINT chk_orders_nonneg CHECK (delivery_fee >= 0 AND discount_amount >= 0 AND tip_amount >= 0)
);

CREATE INDEX IF NOT EXISTS idx_orders_user ON fct_orders (user_id);
CREATE INDEX IF NOT EXISTS idx_orders_restaurant ON fct_orders (restaurant_id);
CREATE INDEX IF NOT EXISTS idx_orders_date ON fct_orders (order_date);
CREATE INDEX IF NOT EXISTS idx_orders_status ON fct_orders (order_status);

-- ----------------------------------------------------------------------------
-- 6. fct_order_items
-- Grain: 1 row per menu item in an order
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fct_order_items (
    order_item_id           VARCHAR(11) PRIMARY KEY,
    order_id                VARCHAR(10) NOT NULL REFERENCES fct_orders(order_id),
    item_id                 VARCHAR(10) NOT NULL REFERENCES dim_menu_items(item_id),
    quantity                SMALLINT NOT NULL,
    unit_price              NUMERIC(8,2) NOT NULL,
    item_subtotal           NUMERIC(10,2) NOT NULL,

    CONSTRAINT chk_order_items_qty CHECK (quantity >= 1),
    CONSTRAINT chk_order_items_price CHECK (unit_price > 0),
    CONSTRAINT chk_order_items_math CHECK (item_subtotal = round(quantity * unit_price, 2))
);

CREATE INDEX IF NOT EXISTS idx_order_items_order ON fct_order_items (order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_item ON fct_order_items (item_id);

-- ----------------------------------------------------------------------------
-- 7. fct_events
-- Grain: 1 row per granular clickstream action
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fct_events (
    event_id                VARCHAR(12) PRIMARY KEY,
    session_id              VARCHAR(10) NOT NULL REFERENCES fct_sessions(session_id),
    user_id                 VARCHAR(10) NOT NULL REFERENCES dim_users(user_id),
    event_timestamp         TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    event_date              DATE NOT NULL,
    event_type              VARCHAR(50) NOT NULL,
    screen_name             VARCHAR(50) NOT NULL,
    restaurant_id           VARCHAR(10) REFERENCES dim_restaurants(restaurant_id),
    item_id                 VARCHAR(10) REFERENCES dim_menu_items(item_id),

    CONSTRAINT chk_events_type CHECK (event_type IN (
        'app_open', 'search_restaurant', 'view_restaurant', 'view_menu_item',
        'add_to_cart', 'remove_from_cart', 'initiate_checkout', 'apply_coupon', 'order_confirmed'
    )),
    CONSTRAINT chk_events_screen CHECK (screen_name IN (
        'Home', 'Search', 'RestaurantPage', 'Cart', 'Checkout', 'OrderTracking'
    ))
);

CREATE INDEX IF NOT EXISTS idx_events_session ON fct_events (session_id);
CREATE INDEX IF NOT EXISTS idx_events_user_ts ON fct_events (user_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_events_type_date ON fct_events (event_type, event_date);

-- ----------------------------------------------------------------------------
-- 8. fct_experiment_assignments
-- Grain: 1 row per user A/B test variant assignment
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fct_experiment_assignments (
    assignment_id           VARCHAR(10) PRIMARY KEY,
    user_id                 VARCHAR(10) NOT NULL REFERENCES dim_users(user_id),
    experiment_id           VARCHAR(50) NOT NULL,
    experiment_name         VARCHAR(100) NOT NULL,
    variant                 VARCHAR(20) NOT NULL,
    assigned_at             TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    assigned_date           DATE NOT NULL,

    CONSTRAINT chk_exp_variant CHECK (variant IN ('control', 'treatment')),
    CONSTRAINT chk_exp_id CHECK (experiment_id IN (
        'EXP_CHECKOUT_ONE_CLICK', 'EXP_DYNAMIC_DELIVERY_FEE'
    ))
);

CREATE INDEX IF NOT EXISTS idx_exp_experiment_variant ON fct_experiment_assignments (experiment_id, variant);
CREATE INDEX IF NOT EXISTS idx_exp_user ON fct_experiment_assignments (user_id);

-- ----------------------------------------------------------------------------
-- Analytical Views (Standard Alias Layer)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW users AS SELECT * FROM dim_users;
CREATE OR REPLACE VIEW restaurants AS SELECT * FROM dim_restaurants;
CREATE OR REPLACE VIEW menu_items AS SELECT * FROM dim_menu_items;
CREATE OR REPLACE VIEW sessions AS SELECT * FROM fct_sessions;
CREATE OR REPLACE VIEW orders AS SELECT * FROM fct_orders;
CREATE OR REPLACE VIEW order_items AS SELECT * FROM fct_order_items;
CREATE OR REPLACE VIEW events AS SELECT * FROM fct_events;
CREATE OR REPLACE VIEW experiment_assignments AS SELECT * FROM fct_experiment_assignments;

-- ----------------------------------------------------------------------------
-- 9. Customer Cohort Retention Analytical Model
-- Grain: 1 row per (cohort_month, activity_month)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_customer_cohort_retention AS
WITH cohort_sizes AS (
    SELECT
        signup_cohort_month AS cohort_month,
        COUNT(DISTINCT user_id) AS cohort_size
    FROM dim_users
    GROUP BY signup_cohort_month
),
calendar_months AS (
    SELECT DISTINCT TO_CHAR(order_date, 'YYYY-MM') AS activity_month
    FROM fct_orders
),
cohort_calendar_grid AS (
    SELECT
        c.cohort_month,
        m.activity_month,
        (CAST(SUBSTRING(m.activity_month FROM 1 FOR 4) AS INT) - CAST(SUBSTRING(c.cohort_month FROM 1 FOR 4) AS INT)) * 12 +
        (CAST(SUBSTRING(m.activity_month FROM 6 FOR 2) AS INT) - CAST(SUBSTRING(c.cohort_month FROM 6 FOR 2) AS INT)) AS cohort_age_months,
        c.cohort_size
    FROM cohort_sizes c
    CROSS JOIN calendar_months m
    WHERE m.activity_month >= c.cohort_month
),
monthly_activity AS (
    SELECT
        u.signup_cohort_month AS cohort_month,
        TO_CHAR(o.order_date, 'YYYY-MM') AS activity_month,
        COUNT(DISTINCT o.user_id) AS retained_users
    FROM dim_users u
    JOIN fct_orders o ON u.user_id = o.user_id
    WHERE o.order_status = 'delivered'
    GROUP BY u.signup_cohort_month, TO_CHAR(o.order_date, 'YYYY-MM')
)
SELECT
    g.cohort_month,
    g.activity_month,
    g.cohort_age_months,
    ('Month ' || g.cohort_age_months::TEXT) AS cohort_age_label,
    g.cohort_size,
    COALESCE(a.retained_users, 0) AS retained_users,
    ROUND(COALESCE(a.retained_users, 0)::NUMERIC / g.cohort_size, 4) AS retention_rate,
    ROUND((COALESCE(a.retained_users, 0)::NUMERIC / g.cohort_size) * 100, 2) AS retention_rate_pct
FROM cohort_calendar_grid g
LEFT JOIN monthly_activity a 
    ON g.cohort_month = a.cohort_month 
   AND g.activity_month = a.activity_month
ORDER BY g.cohort_month, g.cohort_age_months;

CREATE OR REPLACE VIEW customer_cohort_retention AS
SELECT * FROM v_customer_cohort_retention;

-- ----------------------------------------------------------------------------
-- 10. Customer RFM Segmentation Analytical Model
-- Grain: 1 row per customer (user_id)
-- Reference Snapshot Date: 2025-12-31
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW agg_customer_rfm AS
WITH delivered_customers AS (
    SELECT
        u.user_id,
        DATE '2025-12-31' AS snapshot_date,
        MAX(o.order_date) AS last_delivered_order_date,
        (DATE '2025-12-31' - MAX(o.order_date))::INTEGER AS recency_days,
        COUNT(o.order_id)::INTEGER AS frequency,
        ROUND(SUM(o.subtotal_amount), 2) AS monetary_value
    FROM dim_users u
    JOIN fct_orders o ON u.user_id = o.user_id
    WHERE o.order_status = 'delivered'
    GROUP BY u.user_id
),
scored_customers AS (
    SELECT
        user_id,
        snapshot_date,
        last_delivered_order_date,
        recency_days,
        frequency,
        monetary_value,
        NTILE(5) OVER (ORDER BY recency_days DESC, last_delivered_order_date ASC, user_id ASC)::SMALLINT AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC, monetary_value ASC, user_id ASC)::SMALLINT AS f_score,
        NTILE(5) OVER (ORDER BY monetary_value ASC, frequency ASC, user_id ASC)::SMALLINT AS m_score
    FROM delivered_customers
),
classified_active AS (
    SELECT
        user_id,
        snapshot_date,
        last_delivered_order_date,
        recency_days,
        frequency,
        monetary_value,
        r_score,
        f_score,
        m_score,
        (r_score + f_score + m_score)::SMALLINT AS rfm_score,
        (r_score::TEXT || f_score::TEXT || m_score::TEXT) AS rfm_score_group,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score = 1 AND f_score >= 4 AND m_score >= 4 THEN 'Cannot Lose Them'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score BETWEEN 2 AND 3 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1 THEN 'Recent Customers'
            WHEN r_score = 2 AND f_score >= 3 THEN 'Customers Needing Attention'
            WHEN r_score = 1 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score = 3 AND f_score <= 2 THEN 'Promising Customers'
            WHEN r_score = 2 AND f_score <= 2 THEN 'Hibernating'
            WHEN r_score = 1 AND f_score <= 2 THEN 'Lost Customers'
            ELSE 'Others'
        END AS rfm_segment
    FROM scored_customers
),
unclassified AS (
    SELECT
        u.user_id,
        DATE '2025-12-31' AS snapshot_date,
        NULL::DATE AS last_delivered_order_date,
        NULL::INTEGER AS recency_days,
        0::INTEGER AS frequency,
        0.00::NUMERIC(10,2) AS monetary_value,
        NULL::SMALLINT AS r_score,
        NULL::SMALLINT AS f_score,
        NULL::SMALLINT AS m_score,
        NULL::SMALLINT AS rfm_score,
        NULL::TEXT AS rfm_score_group,
        'Unclassified (No Delivered Orders)'::TEXT AS rfm_segment
    FROM dim_users u
    WHERE NOT EXISTS (
        SELECT 1 FROM fct_orders o 
        WHERE o.user_id = u.user_id AND o.order_status = 'delivered'
    )
)
SELECT * FROM classified_active
UNION ALL
SELECT * FROM unclassified
ORDER BY user_id;

-- ----------------------------------------------------------------------------
-- 11. Conversion Funnel Analytical View
-- Grain: 1 row per funnel stage (7 sequential stages)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW agg_conversion_funnel AS
WITH session_first_events AS (
    SELECT
        session_id,
        MIN(CASE WHEN event_type = 'app_open' THEN event_timestamp END) AS t_app_open,
        MIN(CASE WHEN event_type = 'search_restaurant' THEN event_timestamp END) AS t_search,
        MIN(CASE WHEN event_type = 'view_restaurant' THEN event_timestamp END) AS t_view_rest,
        MIN(CASE WHEN event_type = 'view_menu_item' THEN event_timestamp END) AS t_view_item,
        MIN(CASE WHEN event_type = 'add_to_cart' THEN event_timestamp END) AS t_add_cart,
        MIN(CASE WHEN event_type = 'initiate_checkout' THEN event_timestamp END) AS t_checkout,
        MIN(CASE WHEN event_type = 'order_confirmed' THEN event_timestamp END) AS t_order_conf
    FROM fct_events
    GROUP BY session_id
),
funnel_aggregates AS (
    SELECT
        COUNT(*) AS total_sessions,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL) AS s1_app_open,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open) AS s2_search,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open AND t_view_rest >= t_search) AS s3_view_rest,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open AND t_view_rest >= t_search AND t_view_item >= t_view_rest) AS s4_view_item,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open AND t_view_rest >= t_search AND t_view_item >= t_view_rest AND t_add_cart >= t_view_item) AS s5_add_cart,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open AND t_view_rest >= t_search AND t_view_item >= t_view_rest AND t_add_cart >= t_view_item AND t_checkout >= t_add_cart) AS s6_checkout,
        COUNT(*) FILTER (WHERE t_app_open IS NOT NULL AND t_search >= t_app_open AND t_view_rest >= t_search AND t_view_item >= t_view_rest AND t_add_cart >= t_view_item AND t_checkout >= t_add_cart AND t_order_conf >= t_checkout) AS s7_order_conf,
        COUNT(*) FILTER (WHERE t_search IS NOT NULL) AS ns_search,
        COUNT(*) FILTER (WHERE t_view_rest IS NOT NULL) AS ns_view_rest,
        COUNT(*) FILTER (WHERE t_view_item IS NOT NULL) AS ns_view_item,
        COUNT(*) FILTER (WHERE t_add_cart IS NOT NULL) AS ns_add_cart,
        COUNT(*) FILTER (WHERE t_checkout IS NOT NULL) AS ns_checkout,
        COUNT(*) FILTER (WHERE t_order_conf IS NOT NULL) AS ns_order_conf
    FROM session_first_events
),
event_counts AS (
    SELECT
        COUNT(*) FILTER (WHERE event_type = 'app_open') AS ev_app_open,
        COUNT(*) FILTER (WHERE event_type = 'search_restaurant') AS ev_search,
        COUNT(*) FILTER (WHERE event_type = 'view_restaurant') AS ev_view_rest,
        COUNT(*) FILTER (WHERE event_type = 'view_menu_item') AS ev_view_item,
        COUNT(*) FILTER (WHERE event_type = 'add_to_cart') AS ev_add_cart,
        COUNT(*) FILTER (WHERE event_type = 'initiate_checkout') AS ev_checkout,
        COUNT(*) FILTER (WHERE event_type = 'order_confirmed') AS ev_order_conf
    FROM fct_events
),
stages AS (
    SELECT 
        1 AS stage_order,
        '1. App Open' AS stage_name,
        'app_open' AS event_type,
        fa.s1_app_open AS distinct_sessions,
        fa.s1_app_open AS non_sequential_sessions,
        ec.ev_app_open AS total_events,
        NULL::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        2 AS stage_order,
        '2. Restaurant Search' AS stage_name,
        'search_restaurant' AS event_type,
        fa.s2_search AS distinct_sessions,
        fa.ns_search AS non_sequential_sessions,
        ec.ev_search AS total_events,
        fa.s1_app_open::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        3 AS stage_order,
        '3. Restaurant View' AS stage_name,
        'view_restaurant' AS event_type,
        fa.s3_view_rest AS distinct_sessions,
        fa.ns_view_rest AS non_sequential_sessions,
        ec.ev_view_rest AS total_events,
        fa.s2_search::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        4 AS stage_order,
        '4. Menu View' AS stage_name,
        'view_menu_item' AS event_type,
        fa.s4_view_item AS distinct_sessions,
        fa.ns_view_item AS non_sequential_sessions,
        ec.ev_view_item AS total_events,
        fa.s3_view_rest::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        5 AS stage_order,
        '5. Add to Cart' AS stage_name,
        'add_to_cart' AS event_type,
        fa.s5_add_cart AS distinct_sessions,
        fa.ns_add_cart AS non_sequential_sessions,
        ec.ev_add_cart AS total_events,
        fa.s4_view_item::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        6 AS stage_order,
        '6. Checkout Initiated' AS stage_name,
        'initiate_checkout' AS event_type,
        fa.s6_checkout AS distinct_sessions,
        fa.ns_checkout AS non_sequential_sessions,
        ec.ev_checkout AS total_events,
        fa.s5_add_cart::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
    UNION ALL
    SELECT 
        7 AS stage_order,
        '7. Order Confirmed' AS stage_name,
        'order_confirmed' AS event_type,
        fa.s7_order_conf AS distinct_sessions,
        fa.ns_order_conf AS non_sequential_sessions,
        ec.ev_order_conf AS total_events,
        fa.s6_checkout::numeric AS prev_stage_sessions
    FROM funnel_aggregates fa CROSS JOIN event_counts ec
)
SELECT
    stage_order,
    stage_name,
    event_type,
    distinct_sessions,
    non_sequential_sessions,
    total_events,
    ROUND((distinct_sessions::numeric / 180000.0) * 100, 2) AS conversion_from_app_open_pct,
    ROUND(COALESCE((distinct_sessions::numeric / NULLIF(prev_stage_sessions, 0)) * 100, 100.0), 2) AS step_conversion_pct,
    ROUND(COALESCE((1.0 - (distinct_sessions::numeric / NULLIF(prev_stage_sessions, 0))) * 100, 0.0), 2) AS step_drop_off_pct
FROM stages
ORDER BY stage_order;

-- ----------------------------------------------------------------------------
-- 12. Experimentation & A/B Testing Pre-Aggregated Analytical View
-- Grain: 1 row per (experiment_id, variant) [4 rows total]
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW agg_experiment_results AS
WITH user_post_exposure AS (
    SELECT
        exp.experiment_id,
        exp.experiment_name,
        exp.variant,
        exp.user_id,
        MAX(CASE WHEN o.order_timestamp >= exp.assigned_at THEN 1 ELSE 0 END) AS is_converted
    FROM fct_experiment_assignments exp
    LEFT JOIN fct_orders o
        ON exp.user_id = o.user_id
        AND o.order_timestamp >= exp.assigned_at
    GROUP BY exp.experiment_id, exp.experiment_name, exp.variant, exp.user_id
),
variant_agg AS (
    SELECT
        experiment_id,
        experiment_name,
        variant,
        COUNT(DISTINCT user_id) AS assigned_users,
        COALESCE(SUM(is_converted), 0)::BIGINT AS converted_users
    FROM user_post_exposure
    GROUP BY experiment_id, experiment_name, variant
),
experiment_stats AS (
    SELECT
        experiment_id,
        MAX(assigned_users) FILTER (WHERE variant = 'control') AS n_c,
        MAX(assigned_users) FILTER (WHERE variant = 'treatment') AS n_t,
        MAX(converted_users) FILTER (WHERE variant = 'control') AS x_c,
        MAX(converted_users) FILTER (WHERE variant = 'treatment') AS x_t
    FROM variant_agg
    GROUP BY experiment_id
),
z_calc AS (
    SELECT
        experiment_id,
        (x_c::NUMERIC / NULLIF(n_c, 0)) AS p_c,
        (x_t::NUMERIC / NULLIF(n_t, 0)) AS p_t,
        ((x_c + x_t)::NUMERIC / NULLIF(n_c + n_t, 0)) AS p_pool,
        n_c,
        n_t
    FROM experiment_stats
),
stats_final AS (
    SELECT
        experiment_id,
        ROUND((p_t - p_c) * 100, 2) AS conversion_difference_pp,
        ((p_t - p_c) / NULLIF(SQRT(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t)), 0)) AS z_raw
    FROM z_calc
)
SELECT
    v.experiment_id,
    v.experiment_name,
    v.variant,
    v.assigned_users,
    v.converted_users,
    ROUND(v.converted_users::NUMERIC / NULLIF(v.assigned_users, 0), 4) AS conversion_rate,
    ROUND(v.converted_users::NUMERIC / NULLIF(v.assigned_users, 0) * 100, 2) AS conversion_rate_pct,
    s.conversion_difference_pp,
    ROUND(s.z_raw::NUMERIC, 3) AS z_statistic,
    ROUND(
        LEAST(1.0, GREATEST(0.0,
            (1.0 - SQRT(GREATEST(0.0, 1.0 - EXP(
                -(POWER(s.z_raw, 2) / 2.0) * ((4.0 / PI() + 0.147 * (POWER(s.z_raw, 2) / 2.0)) / (1.0 + 0.147 * (POWER(s.z_raw, 2) / 2.0)))
            ))))
        ))::NUMERIC, 4
    ) AS p_value,
    CASE
        WHEN ABS(s.z_raw) >= 1.96 THEN 'REJECT H0: Statistically Significant at 95% Confidence (p <= 0.05)'
        ELSE 'FAIL TO REJECT H0: Not Statistically Significant (Inconclusive, p > 0.05)'
    END AS statistical_significance
FROM variant_agg v
JOIN stats_final s ON v.experiment_id = s.experiment_id
ORDER BY v.experiment_id ASC, v.variant ASC;



