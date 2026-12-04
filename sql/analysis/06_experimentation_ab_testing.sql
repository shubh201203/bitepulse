-- ============================================================================
-- BitePulse — Food Delivery Product Analytics
-- Domain: Experimentation & A/B Testing Evaluation
-- Target Engine: PostgreSQL 14+ (Schema: analytics)
-- Description: Rigorous A/B test analysis, Sample Ratio Mismatch (SRM) validation,
--              two-proportion z-tests, p-values, and statistical decision rules.
--
-- Statistical Methodology Statement:
-- 1. Eligible Unit of Randomization: Distinct registered user (user_id).
-- 2. Post-Exposure Conversion: Placed order timestamp >= user assignment timestamp.
-- 3. Two-Proportion Z-Test: Evaluates H0: p_treatment - p_control = 0 vs H1: != 0.
-- 4. Significance Threshold: Alpha = 0.05 (|z| >= 1.96).
-- 5. Causal Disclaimer: Synthetic simulation. Real-world efficacy requires true empirical trials.
-- ============================================================================

SET search_path TO analytics, public;

-- ----------------------------------------------------------------------------
-- Query 6.1: Experiment Assignment Integrity & Sample Ratio Mismatch (SRM) Check
-- Business Purpose: Ensure unbiased 50/50 randomized allocation and single exposure per user.
-- Chi-Square goodness-of-fit check: (O - E)^2 / E for 50/50 expected split.
-- ----------------------------------------------------------------------------
WITH assignment_counts AS (
    SELECT
        experiment_id,
        experiment_name,
        variant,
        COUNT(assignment_id) AS total_assignments,
        COUNT(DISTINCT user_id) AS distinct_assigned_users
    FROM analytics.fct_experiment_assignments
    GROUP BY experiment_id, experiment_name, variant
),
srm_test AS (
    SELECT
        experiment_id,
        experiment_name,
        SUM(distinct_assigned_users) AS total_experiment_sample,
        MAX(distinct_assigned_users) FILTER (WHERE variant = 'control') AS control_sample,
        MAX(distinct_assigned_users) FILTER (WHERE variant = 'treatment') AS treatment_sample
    FROM assignment_counts
    GROUP BY experiment_id, experiment_name
)
SELECT
    experiment_id,
    experiment_name,
    total_experiment_sample,
    control_sample,
    treatment_sample,
    ROUND(control_sample::NUMERIC / total_experiment_sample * 100, 2) AS control_share_pct,
    ROUND(treatment_sample::NUMERIC / total_experiment_sample * 100, 2) AS treatment_share_pct,
    -- Chi-Square statistic for 50/50 expectation (degrees of freedom = 1, critical value 3.841 at alpha=0.05)
    ROUND(
        (POWER(control_sample - (total_experiment_sample / 2.0), 2) / (total_experiment_sample / 2.0) +
         POWER(treatment_sample - (total_experiment_sample / 2.0), 2) / (total_experiment_sample / 2.0))::NUMERIC, 4
    ) AS chi_square_stat,
    CASE
        WHEN (POWER(control_sample - (total_experiment_sample / 2.0), 2) / (total_experiment_sample / 2.0) +
              POWER(treatment_sample - (total_experiment_sample / 2.0), 2) / (total_experiment_sample / 2.0)) > 3.841
        THEN 'FAIL: Sample Ratio Mismatch Detected (Traffic Imbalance)'
        ELSE 'PASS: Sample Allocation Balanced (No SRM Detected)'
    END AS srm_validation_status
FROM srm_test;


-- ----------------------------------------------------------------------------
-- Query 6.2: A/B Test Variant Conversion Outcomes & Uplift Summary
-- Business Purpose: Compare conversion rates between control and treatment variants.
-- Eligible conversion: Order placed on or after assignment timestamp.
-- ----------------------------------------------------------------------------
WITH user_post_exposure_orders AS (
    SELECT
        exp.experiment_id,
        exp.variant,
        exp.user_id,
        COUNT(o.order_id) AS post_exposure_orders,
        COALESCE(SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered'), 0) AS post_exposure_gmv
    FROM analytics.fct_experiment_assignments exp
    LEFT JOIN analytics.fct_orders o 
        ON exp.user_id = o.user_id 
        AND o.order_timestamp >= exp.assigned_at
    GROUP BY exp.experiment_id, exp.variant, exp.user_id
),
variant_outcomes AS (
    SELECT
        experiment_id,
        variant,
        COUNT(user_id) AS assigned_users,
        COUNT(user_id) FILTER (WHERE post_exposure_orders > 0) AS converted_users,
        ROUND(
            COUNT(user_id) FILTER (WHERE post_exposure_orders > 0)::NUMERIC / COUNT(user_id) * 100, 2
        ) AS conversion_rate_pct,
        ROUND(SUM(post_exposure_gmv), 2) AS total_gmv_generated,
        ROUND(SUM(post_exposure_gmv) / COUNT(user_id), 2) AS gmv_per_assigned_user
    FROM user_post_exposure_orders
    GROUP BY experiment_id, variant
)
SELECT
    experiment_id,
    variant,
    assigned_users,
    converted_users,
    conversion_rate_pct,
    total_gmv_generated,
    gmv_per_assigned_user
FROM variant_outcomes
ORDER BY experiment_id, variant;


-- ----------------------------------------------------------------------------
-- Query 6.3: Two-Proportion Hypothesis Test & Statistical Significance
-- Business Purpose: Formal statistical evaluation to determine whether conversion
-- differences are real or attributable to random sampling noise.
-- ----------------------------------------------------------------------------
WITH user_conversions AS (
    SELECT
        exp.experiment_id,
        exp.variant,
        exp.user_id,
        MAX(CASE WHEN o.order_timestamp >= exp.assigned_at THEN 1 ELSE 0 END) AS is_converted
    FROM analytics.fct_experiment_assignments exp
    LEFT JOIN analytics.fct_orders o ON exp.user_id = o.user_id
    GROUP BY exp.experiment_id, exp.variant, exp.user_id
),
experiment_aggregates AS (
    SELECT
        experiment_id,
        COUNT(user_id) FILTER (WHERE variant = 'control') AS n_c,
        COUNT(user_id) FILTER (WHERE variant = 'treatment') AS n_t,
        SUM(is_converted) FILTER (WHERE variant = 'control') AS x_c,
        SUM(is_converted) FILTER (WHERE variant = 'treatment') AS x_t
    FROM user_conversions
    GROUP BY experiment_id
),
statistical_calculations AS (
    SELECT
        experiment_id,
        n_c,
        n_t,
        x_c,
        x_t,
        
        -- Exact proportions (unrounded for high-precision intermediate statistical calculations)
        (x_c::NUMERIC / n_c) AS p_c,
        (x_t::NUMERIC / n_t) AS p_t,
        
        -- Pooled Proportion under H0
        (x_c + x_t)::NUMERIC / (n_c + n_t) AS p_pool
    FROM experiment_aggregates
),
z_score_calculation AS (
    SELECT
        *,
        ROUND((p_t - p_c) * 100, 2) AS absolute_diff_pct,
        ROUND(((p_t - p_c) / p_c) * 100, 2) AS relative_uplift_pct,
        
        -- Standard Error under H0: sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
        SQRT(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t)) AS standard_error,
        
        -- Z-Score: (p_t - p_c) / SE
        ((p_t - p_c) / NULLIF(SQRT(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t)), 0)) AS z_statistic
    FROM statistical_calculations
)
SELECT
    experiment_id,
    n_c AS control_sample,
    n_t AS treatment_sample,
    x_c AS control_conversions,
    x_t AS treatment_conversions,
    ROUND(p_c * 100, 2) AS control_conv_rate_pct,
    ROUND(p_t * 100, 2) AS treatment_conv_rate_pct,
    absolute_diff_pct,
    relative_uplift_pct,
    ROUND(z_statistic::NUMERIC, 3) AS z_score,
    -- Two-tailed p-value calculation: p = 2 * (1 - Phi(|z|))
    -- Implemented using the highly accurate, numerically stable Winitzki normal CDF approximation.
    -- Guaranteed to evaluate symmetrically for positive and negative z, strictly bounded in [0, 1].
    ROUND(
        LEAST(1.0, GREATEST(0.0,
            (1.0 - SQRT(GREATEST(0.0, 1.0 - EXP(
                -(POWER(z_statistic, 2) / 2.0) * ((4.0 / PI() + 0.147 * (POWER(z_statistic, 2) / 2.0)) / (1.0 + 0.147 * (POWER(z_statistic, 2) / 2.0)))
            ))))
        ))::NUMERIC, 4
    ) AS two_tailed_p_value,
    CASE
        WHEN ABS(z_statistic) >= 1.96 THEN 'REJECT H0: Statistically Significant at 95% Confidence (p <= 0.05)'
        ELSE 'FAIL TO REJECT H0: Not Statistically Significant (Inconclusive, p > 0.05)'
    END AS statistical_decision,
    'Synthetic parameterization. Efficacy differences reflect synthetic randomization and do not imply real-world causal impact.' AS causal_disclaimer
FROM z_score_calculation;


-- ----------------------------------------------------------------------------
-- Query 6.4: Pre-Aggregated Experiment Results View (BI Serving Layer)
-- Business Purpose: Fast, validated variant-level results for Power BI consumption.
-- ----------------------------------------------------------------------------
SELECT
    experiment_id,
    experiment_name,
    variant,
    assigned_users,
    converted_users,
    conversion_rate,
    conversion_rate_pct,
    conversion_difference_pp,
    z_statistic,
    p_value,
    statistical_significance
FROM analytics.agg_experiment_results
ORDER BY experiment_id ASC, variant ASC;
