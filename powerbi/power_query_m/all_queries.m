// ----------------------------------------------------------------------------
// 1. Database Connection Parameters (Configurable)

// ----------------------------------------------------------------------------
// 2. dim_date (Conformed Calendar Dimension 2025-01-01 to 2025-12-31)

// ----------------------------------------------------------------------------
// 3. dim_users

// ----------------------------------------------------------------------------
// 4. dim_restaurants

// ----------------------------------------------------------------------------
// 5. dim_menu_items

// ----------------------------------------------------------------------------
// 6. fct_sessions

// ----------------------------------------------------------------------------
// 7. fct_orders

// ----------------------------------------------------------------------------
// 8. fct_order_items

// ----------------------------------------------------------------------------
// 9. fct_events

// ----------------------------------------------------------------------------
// 10. fct_experiment_assignments

// ----------------------------------------------------------------------------
// 11. agg_customer_retention (Customer Cohort Retention Matrix)

// ----------------------------------------------------------------------------
// 12. agg_customer_rfm (Customer RFM Segmentation Model)
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database("localhost:5432", "bitepulse_db"),
    analytics_view = Source{[Schema="analytics",Item="agg_customer_rfm"]}[Data],
    #"Changed Type" = Table.TransformColumnTypes(analytics_view,{
        {"user_id", type text},
        {"snapshot_date", type date},
        {"last_delivered_order_date", type date},
        {"recency_days", Int64.Type},
        {"frequency", Int64.Type},
        {"monetary_value", Currency.Type},
        {"r_score", Int64.Type},
        {"f_score", Int64.Type},
        {"m_score", Int64.Type},
        {"rfm_score", Int64.Type},
        {"rfm_score_group", type text},
        {"rfm_segment", type text}
    })
in
    #"Changed Type"


// ----------------------------------------------------------------------------
// 13. agg_conversion_funnel (Validated 7-Stage Clickstream Conversion Funnel)
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database("localhost:5432", "bitepulse_db"),
    analytics_view = Source{[Schema="analytics",Item="agg_conversion_funnel"]}[Data],
    #"Changed Type" = Table.TransformColumnTypes(analytics_view,{
        {"stage_order", Int64.Type},
        {"stage_name", type text},
        {"event_type", type text},
        {"distinct_sessions", Int64.Type},
        {"non_sequential_sessions", Int64.Type},
        {"total_events", Int64.Type},
        {"conversion_from_app_open_pct", Percentage.Type},
        {"step_conversion_pct", Percentage.Type},
        {"step_drop_off_pct", Percentage.Type}
    })
in
    #"Changed Type"


// ----------------------------------------------------------------------------
// 14. agg_experiment_results (Pre-Aggregated A/B Experiment Variant Results)
// ----------------------------------------------------------------------------
let
    Source = PostgreSQL.Database("localhost:5432", "bitepulse_db"),
    analytics_view = Source{[Schema="analytics",Item="agg_experiment_results"]}[Data],
    #"Changed Type" = Table.TransformColumnTypes(analytics_view,{
        {"experiment_id", type text},
        {"experiment_name", type text},
        {"variant", type text},
        {"assigned_users", Int64.Type},
        {"converted_users", Int64.Type},
        {"conversion_rate", type number},
        {"conversion_rate_pct", type number},
        {"conversion_difference_pp", type number},
        {"z_statistic", type number},
        {"p_value", type number},
        {"statistical_significance", type text}
    })
in
    #"Changed Type"
