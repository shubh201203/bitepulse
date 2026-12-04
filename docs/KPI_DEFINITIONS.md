# BitePulse — KPI Definitions & Calculation Contracts

This reference specifies the authoritative business definition, population scope, SQL formula, and Power BI DAX implementation for every KPI used across BitePulse's analytical suite and 6-page dashboard.

> [!IMPORTANT]
> **Population Boundaries:** Similarly named metrics are never interchangeable across populations. Always distinguish **Placed Orders** (all 50,000 submitted orders) from **Delivered Orders** (45,516 fulfilled orders), and **Lifetime Placed Repeat Customers** (8,608) from **Monthly Repeat Customers (Delivered)** (prior-history delivered repeat buyers per month).

---

## 1. Revenue, Monetization & Order Economics

| KPI Name | Population Scope | Business Definition | SQL Definition (`analytics.fct_orders`) | DAX Expression (`_Measures`) | 2025 Verified Value |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Placed Orders** | All placed orders | Total customer orders submitted across all terminal statuses (`delivered`, `cancelled_by_user`, `cancelled_by_restaurant`, `refunded`). | `COUNT(order_id)` | `COUNTROWS('fct_orders')` | **50,000** |
| **Delivered Orders** | Delivered orders only | Orders successfully delivered to customers (`order_status = 'delivered'`). | `COUNT(order_id) FILTER (WHERE order_status = 'delivered')` | `CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered")` | **45,516** |
| **Placed Gross Subtotal** | All placed orders | Gross food subtotal across all inbound demand prior to cancellations or refunds. | `SUM(subtotal_amount)` | `SUM('fct_orders'[subtotal_amount])` | **₹33,527,479.00** |
| **Delivered Revenue (GMV)** | Delivered orders only | Realized merchandise value of delivered food orders (basis for merchant settlement and AOV). Excludes cancelled & refunded orders. | `SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered')` | `CALCULATE(SUM('fct_orders'[subtotal_amount]), 'fct_orders'[order_status] = "delivered")` | **₹30,522,897.00** |
| **Average Order Value (AOV)** | Delivered orders only | Average food basket size per delivered order. | `SUM(subtotal_amount) FILTER (WHERE order_status='delivered') / COUNT(*) FILTER (WHERE order_status='delivered')` | `DIVIDE([Delivered Revenue (GMV)], [Delivered Orders], 0)` | **₹670.60** |
| **Platform Commission** | Delivered orders only | Net marketplace commission retained by BitePulse (`subtotal_amount * commission_rate` for delivered orders; ₹0.00 otherwise). | `SUM(platform_commission)` | `SUM('fct_orders'[platform_commission])` | **₹6,077,750.46** |
| **Effective Take Rate %** | Delivered GMV | Net platform commission as a proportion of Delivered Revenue (GMV). | `SUM(platform_commission) / NULLIF(SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered'), 0)` | `DIVIDE([Platform Commission], [Delivered Revenue (GMV)], 0)` | **19.91%** |
| **Customer Billed Total** | All placed orders | Total cash billed (`subtotal_amount + delivery_fee - discount_amount + tip_amount`). | `SUM(total_amount)` | `SUM('fct_orders'[total_amount])` | **₹33,792,554.85** |

---

## 2. Fulfillment, Cancellation & Delivery Operations

| KPI Name | Denominator | Business Definition | SQL Definition | DAX Expression | 2025 Verified Value |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Fulfillment Rate %** | Placed Orders (50,000) | Percentage of submitted orders completed with status `delivered`. | `COUNT(*) FILTER (WHERE order_status = 'delivered')::numeric / COUNT(*)` | `DIVIDE([Delivered Orders], [Placed Orders], 0)` | **91.03%** |
| **User Cancellation Rate %** | Placed Orders (50,000) | Share of orders cancelled by customers prior to preparation (`cancelled_by_user`). | `COUNT(*) FILTER (WHERE order_status = 'cancelled_by_user')::numeric / COUNT(*)` | `DIVIDE([User Cancelled Orders], [Placed Orders], 0)` | **4.44%** (2,221) |
| **Restaurant Cancellation Rate %** | Placed Orders (50,000) | Share of orders rejected by merchants (`cancelled_by_restaurant`). | `COUNT(*) FILTER (WHERE order_status = 'cancelled_by_restaurant')::numeric / COUNT(*)` | `DIVIDE([Restaurant Cancelled Orders], [Placed Orders], 0)` | **2.55%** (1,277) |
| **Refund Rate %** | Placed Orders (50,000) | Share of orders refunded post-delivery (`refunded`). | `COUNT(*) FILTER (WHERE order_status = 'refunded')::numeric / COUNT(*)` | `DIVIDE([Refunded Orders], [Placed Orders], 0)` | **1.97%** (986) |
| **Delivery SLA Rate % (<= 45 min)** | Eligible Delivered Orders (45,516) | Percentage of delivered orders (`order_status = 'delivered'`) with non-null transit time `delivery_time_minutes <= 45`. Excludes cancelled & refunded orders. | `COUNT(*) FILTER (WHERE order_status='delivered' AND delivery_time_minutes <= 45)::numeric / COUNT(*) FILTER (WHERE order_status='delivered')` | `DIVIDE([Orders Within 45 Minutes], [Delivered Orders], 0)` *(with explicit `order_status = "delivered"` and `NOT(ISBLANK(...))`)* | **58.34%** (26,552 / 45,516) |
| **Avg Delivery Time (mins)** | Eligible Delivered Orders (45,516) | Mean courier transit time across delivered orders only. | `AVG(delivery_time_minutes) FILTER (WHERE order_status = 'delivered')` | `CALCULATE(AVERAGE('fct_orders'[delivery_time_minutes]), 'fct_orders'[order_status] = "delivered", NOT(ISBLANK('fct_orders'[delivery_time_minutes])))` | **41.46 mins** |
| **Extreme Delivery Delay Over 60m %** | Eligible Delivered Orders (45,516) | Delivered orders taking strictly longer than 60 minutes. | `COUNT(*) FILTER (WHERE order_status='delivered' AND delivery_time_minutes > 60)::numeric / COUNT(*) FILTER (WHERE order_status='delivered')` | `DIVIDE(Over60Count, EligibleDelivered, 0)` | **10.50%** (4,780 / 45,516) |

---

## 3. Customer Lifecycle, Cohort Retention & RFM

| KPI Name | Population Scope | Business Definition | SQL / View Source | DAX Expression | 2025 Verified Value |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Registered Customers** | All `dim_users` | Total registered customer accounts. | `COUNT(DISTINCT user_id)` from `dim_users` | `DISTINCTCOUNT('dim_users'[user_id])` | **15,000** |
| **Ordering Customers** | Registered users with ≥1 placed order | Distinct customers who submitted at least 1 order (any status). | `COUNT(DISTINCT user_id)` from `fct_orders` | `CALCULATE(DISTINCTCOUNT('fct_orders'[user_id]), NOT(ISBLANK('fct_orders'[user_id])))` | **12,494** |
| **Customer Activation Rate %** | Registered Customers | Share of registered accounts placing at least one order. | `12,494 / 15,000` | `DIVIDE([Ordering Customers], [Registered Customers], 0)` | **83.29%** |
| **Repeat Customers (Overall KPI)** | Ordering Customers (all placed statuses) | Distinct users placing `> 1` order within the active filter context (overall 2025 KPI = 8,608). | `COUNT(*) FILTER (WHERE placed_orders > 1)` (Query 3.2) | `COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) > 1))` | **8,608** (`68.90%` of ordering users) |
| **Monthly Repeat Customers (Delivered)** | Active delivered customers per month | Distinct customers with ≥1 **delivered** order in the selected calendar month who also have **≥2 cumulative delivered orders** through the end of that month (`MaxPeriodDate`). | Query 3.5 (`order_timestamp > first_delivered_ts`, delivered only) | `VAR MaxPeriodDate = MAX('dim_date'[Date]) VAR ActiveDeliveredUsers = CALCULATETABLE(VALUES('fct_orders'[user_id]), 'fct_orders'[order_status] = "delivered") RETURN COUNTROWS(FILTER(ActiveDeliveredUsers, CALCULATE(COUNTROWS('fct_orders'), FILTER(ALL('dim_date'), 'dim_date'[Date] <= MaxPeriodDate), 'fct_orders'[order_status] = "delivered") >= 2))` | **25** (`2025-01`) to **4,750** (`2025-12`) |
| **Cohort Retention Rate** | Registered users in signup cohort | Percentage of users registered in `signup_cohort_month` placing at least one order in `cohort_age_months` (`M0`–`M11`). | `analytics.v_customer_cohort_retention` | `AVERAGE('agg_customer_retention'[retention_rate])` | **13.97% – 57.95%** across 78 cells |
| **RFM Metrics & Segments** | Delivered customers (`12,126` scored; `2,874` unclassified) | Snapshot `2025-12-31`: `recency_days` (days since last delivered order), `frequency` (count of delivered orders), `monetary_value` (sum of delivered subtotal), quintile scored `1..5` via `NTILE(5)` into 10 lifecycle segments. | `analytics.agg_customer_rfm` | `[Total RFM Customers]`, `[Champions]`, `[Loyal Customers]`, `[At-Risk Customers]`, `[Lost Customers]`, `[Average Recency Days]`, `[Average Frequency]`, `[Total Monetary Value]`, `[Customer Segment Share %]` | **12,126** scored (**₹30,522,897.00** delivered GMV) |

---

## 4. Funnel & Experimentation

| KPI Name | Population Scope | Business Definition | SQL / View Source | DAX / Power BI Expression | 2025 Verified Value |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Sequential Funnel (7 Stages)** | All `fct_sessions` (`180,000`) | Distinct sessions progressing chronologically (`app_open` $\to$ `search_restaurant` $\to$ `view_restaurant` $\to$ `view_menu_item` $\to$ `add_to_cart` $\to$ `initiate_checkout` $\to$ `order_confirmed`). Optional `apply_coupon` excluded from mandatory sequence. | `analytics.agg_conversion_funnel` | `agg_conversion_funnel[stage_name]` / `SUM(agg_conversion_funnel[distinct_sessions])` | `180,000` $\to$ `50,000` (**27.78%**) |
| **Session Conversion Rate %** | Total Sessions (`180,000`) | Percentage of sessions reaching `order_confirmed`. | `50,000 / 180,000` | `DIVIDE([Funnel Stage 6 (Order Confirmed)], [Total Sessions], 0)` | **27.78%** |
| **Assigned Users** | Experiment assignments | Distinct users assigned to an experiment variant (counted once per user/experiment). | `analytics.agg_experiment_results` (`assigned_users`) | `SUM('agg_experiment_results'[assigned_users])` | **10,000** |
| **Converted Experiment Users** | Post-exposure assigned users | Distinct assigned users placing ≥1 order where `fct_orders.order_timestamp >= fct_experiment_assignments.assigned_at`. | `analytics.agg_experiment_results` (`converted_users`) | `SUM('agg_experiment_results'[converted_users])` | **7,764** |
| **Experiment Conversion Rate %** | Assigned Users per variant | `converted_users / assigned_users`, evaluated via `DIVIDE()` or `Average` of pre-aggregated `conversion_rate` (never summed). | `analytics.agg_experiment_results` (`conversion_rate`) | `DIVIDE([Converted Experiment Users], [Assigned Users], 0)` | **77.64%** combined (**76.90%–78.19%** across variants) |
