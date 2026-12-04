# BitePulse — DAX Measures Catalog

This document provides a comprehensive technical catalog of all DAX measures defined in the **BitePulse Analytics Semantic Model** (`powerbi/BitePulse_Analytics.Dataset/model.bim`).

---

## 1. Overview and Model Conventions

The BitePulse Power BI semantic model implements a high-performance **Star Schema** backed by VertiPaq in-memory storage. All analytical metrics are isolated within a dedicated measure home table named `_Measures` and organized into logical display folders corresponding to product and business domains.

### 1.1 Formatting Standards
- **Currency:** `"₹"#,##0.00;("₹"#,##0.00);"-"` (explicit Indian Rupee formatting with 2 decimal places and negative accounting brackets).
- **Percentages:** `0.00%` (two decimal places with `%` symbol).
- **Counts / Volumes:** `#,##0` (comma-separated thousands).
- **Ratios / Multipliers:** `0.00` or `0.0`.

### 1.2 Defensive DAX Practices
- **Safe Division:** All ratios and percentages utilize `DIVIDE(Numerator, Denominator, 0)` to guarantee safe division without returning `NaN` or unhandled division-by-zero errors.
- **Anti-Fan-Out Protections:** Line-item aggregations (`fct_order_items`) calculate dish-level subtotal directly via `SUM('fct_order_items'[item_subtotal])` rather than pulling order-level amounts across relationships.
- **Explicit Aggregations:** Measures reference fully qualified table and column names (`'fct_orders'[subtotal_amount]`) while measure references omit table qualifiers (`[Delivered Revenue (GMV)]`) conforming to DAX best practice.
- **Ground Truth Baseline:** All measures have been verified against the production PostgreSQL warehouse (`bitepulse_db`, `analytics` schema, 1,612,787 total rows).

---

## 2. Executive Performance & Unit Economics

**Display Folder:** `_Executive KPIs`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Placed Orders** | `COUNTROWS('fct_orders')` | `#,##0` | All orders across all terminal statuses | `50,000` |
| **Delivered Orders** | `CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered")` | `#,##0` | Orders with status `delivered` | `45,516` |
| **User Cancelled Orders** | `CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "cancelled_by_user")` | `#,##0` | Orders cancelled by customer prior to preparation | `2,221` |
| **Restaurant Cancelled Orders** | `CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "cancelled_by_restaurant")` | `#,##0` | Orders rejected by merchant due to stock-out or peak load | `1,277` |
| **Refunded Orders** | `CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "refunded")` | `#,##0` | Orders refunded post-delivery | `986` |
| **Fulfillment Rate %** | `DIVIDE([Delivered Orders], [Placed Orders], 0)` | `0.00%` | Placed Orders | `91.03%` |
| **User Cancellation Rate %** | `DIVIDE([User Cancelled Orders], [Placed Orders], 0)` | `0.00%` | Placed Orders | `4.44%` |
| **Restaurant Cancellation Rate %** | `DIVIDE([Restaurant Cancelled Orders], [Placed Orders], 0)` | `0.00%` | Placed Orders | `2.55%` |
| **Refund Rate %** | `DIVIDE([Refunded Orders], [Placed Orders], 0)` | `0.00%` | Placed Orders | `1.97%` |
| **Overall Defect Rate %** | `DIVIDE([Placed Orders] - [Delivered Orders], [Placed Orders], 0)` | `0.00%` | Placed Orders (Cancellations + Refunds) | `8.97%` |
| **Placed Gross Subtotal** | `SUM('fct_orders'[subtotal_amount])` | `"₹"#,##0.00` | Inbound gross food demand across all statuses | `₹33,527,479.00` |
| **Delivered Revenue (GMV)** | `CALCULATE(SUM('fct_orders'[subtotal_amount]), 'fct_orders'[order_status] = "delivered")` | `"₹"#,##0.00` | Realized merchandise food turnover from fulfilled orders | `₹30,522,897.00` |
| **Customer Billed Total** | `SUM('fct_orders'[total_amount])` | `"₹"#,##0.00` | Total cash collected from customers (food + delivery + tip - discount) | `₹33,792,554.85` |
| **Delivery Fees** | `SUM('fct_orders'[delivery_fee])` | `"₹"#,##0.00` | Delivery surcharges collected from users | `₹1,303,472.00` |
| **Discounts Deducted** | `SUM('fct_orders'[discount_amount])` | `"₹"#,##0.00` | Promotional platform discounts granted | `₹1,455,336.15` |
| **Courier Tips** | `SUM('fct_orders'[tip_amount])` | `"₹"#,##0.00` | In-app rider gratuities collected on behalf of couriers | `₹416,940.00` |
| **Platform Commission** | `SUM('fct_orders'[platform_commission])` | `"₹"#,##0.00` | Net revenue retained by BitePulse (`subtotal * commission_rate`) | `₹6,077,750.46` |
| **Effective Take Rate %** | `DIVIDE([Platform Commission], [Delivered Revenue (GMV)], 0)` | `0.00%` | Delivered Revenue (GMV) | `19.91%` |
| **Average Order Value (AOV)** | `DIVIDE([Delivered Revenue (GMV)], [Delivered Orders], 0)` | `"₹"#,##0.00` | Delivered Orders | `₹670.60` |
| **Avg Customer Spend per Order** | `DIVIDE([Customer Billed Total], [Placed Orders], 0)` | `"₹"#,##0.00` | Placed Orders | `₹675.85` |

---

## 3. Customer Intelligence & Lifecycle

**Display Folder:** `_Customer Analytics`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Registered Customers** | `DISTINCTCOUNT('dim_users'[user_id])` | `#,##0` | Unique customer accounts in user registry | `15,000` |
| **Ordering Customers** | `CALCULATE(DISTINCTCOUNT('fct_orders'[user_id]), NOT(ISBLANK('fct_orders'[user_id])))` | `#,##0` | Customers with >= 1 placed order | `12,494` |
| **Customer Activation Rate %** | `DIVIDE([Ordering Customers], [Registered Customers], 0)` | `0.00%` | Registered Customers | `83.29%` |
| **Single-Order Customers** | `COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) = 1))` | `#,##0` | Distinct users with exactly 1 order in active filter scope | `3,886` |
| **Repeat Customers** | `COUNTROWS(FILTER(VALUES('dim_users'[user_id]), CALCULATE(COUNTROWS('fct_orders')) > 1))` | `#,##0` | Distinct users with >= 2 placed orders in active filter scope | `8,608` |
| **Repeat Customer Rate %** | `DIVIDE([Repeat Customers], [Ordering Customers], 0)` | `0.00%` | Ordering Customers | `68.90%` |
| **Monthly Repeat Customers** | `VAR MaxPeriodDate = MAX('dim_date'[Date]) VAR ActiveDeliveredUsers = CALCULATETABLE(VALUES('fct_orders'[user_id]), 'fct_orders'[order_status] = "delivered") RETURN COUNTROWS(FILTER(ActiveDeliveredUsers, CALCULATE(COUNTROWS('fct_orders'), FILTER(ALL('dim_date'), 'dim_date'[Date] <= MaxPeriodDate), 'fct_orders'[order_status] = "delivered") >= 2))` | `#,##0` | Distinct delivered buyers in month with >= 2 cumulative delivered orders through month-end | `25` (`2025-01`) to `4,750` (`2025-12`) |
| **Orders per Customer** | `DIVIDE([Placed Orders], [Ordering Customers], 0)` | `0.00` | Ordering Customers | `4.00` |
| **Delivered Revenue per Ordering Customer** | `DIVIDE([Delivered Revenue (GMV)], [Ordering Customers], 0)` | `"₹"#,##0.00` | Ordering Customers | `₹2,443.00` |

---

## 4. Restaurant & Menu Intelligence

**Display Folder:** `_Restaurant & Menu`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Active Restaurants** | `CALCULATE(DISTINCTCOUNT('dim_restaurants'[restaurant_id]), 'dim_restaurants'[is_active] = TRUE())` | `#,##0` | Merchant locations marked active | `332` |
| **Total Menu Items** | `CALCULATE(DISTINCTCOUNT('dim_menu_items'[item_id]), TREATAS(VALUES('dim_restaurants'[restaurant_id]), 'dim_menu_items'[restaurant_id]))` | `#,##0` | Dish catalog offerings (respects restaurant filter via TREATAS) | `5,000` |
| **Units Ordered** | `SUM('fct_order_items'[quantity])` | `#,##0` | Cumulative dish portions ordered | `160,255` |
| **Units Delivered** | `CALCULATE(SUM('fct_order_items'[quantity]), 'fct_orders'[order_status] = "delivered")` | `#,##0` | Portions in successfully delivered orders | `145,915` |
| **Delivered Item Revenue** | `CALCULATE(SUM('fct_order_items'[item_subtotal]), 'fct_orders'[order_status] = "delivered")` | `"₹"#,##0.00` | Line-item food turnover (matches GMV; anti-fan-out) | `₹30,522,897.00` |
| **Avg Units per Order Item** | `DIVIDE([Units Ordered], COUNTROWS('fct_order_items'), 0)` | `0.00` | Total line-item records (115,952 items) | `1.38` |
| **Restaurant Commission Contribution %** | `DIVIDE([Platform Commission], CALCULATE([Platform Commission], ALLSELECTED('dim_restaurants')), 0)` | `0.00%` | Total commission across currently selected restaurants | Context-dependent |
| **Restaurant Rank by GMV** | `IF(HASONEVALUE('dim_restaurants'[restaurant_name]), RANKX(ALLSELECTED('dim_restaurants'), [Delivered Revenue (GMV)], , DESC, Dense))` | `#,##0` | Dynamic rank within selected restaurant set | 1 to 200 |
| **Menu Item Category Rank** | `IF(HASONEVALUE('dim_menu_items'[item_name]), RANKX(ALLEXCEPT('dim_menu_items', 'dim_menu_items'[item_category]), [Delivered Item Revenue], , DESC, Dense))` | `#,##0` | Dynamic rank within item category | Category-specific |

---

## 5. Funnel & Session Conversion

**Display Folder:** `_Funnel & Engagement`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Total Sessions** | `COUNTROWS('fct_sessions')` | `#,##0` | Total user browsing sessions logged | `180,000` |
| **Bounce Sessions** | `CALCULATE(COUNTROWS('fct_sessions'), 'fct_sessions'[is_bounce] = TRUE())` | `#,##0` | Sessions with 1 event and duration < 30s | `25,981` |
| **Bounce Rate %** | `DIVIDE([Bounce Sessions], [Total Sessions], 0)` | `0.00%` | Total Sessions | `14.43%` |
| **Avg Session Duration (sec)** | `AVERAGE('fct_sessions'[duration_seconds])` | `#,##0.0` | Average session length in seconds | `488.2 sec` |
| **Funnel Stage 1 (App Open)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "app_open")` | `#,##0` | Sessions triggering `app_open` | `180,000` |
| **Funnel Stage 2 (View Restaurant)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "view_restaurant")` | `#,##0` | Sessions viewing restaurant detail | `136,307` |
| **Funnel Stage 3 (View Menu Item)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "view_menu_item")` | `#,##0` | Sessions viewing item detail | `103,572` |
| **Funnel Stage 4 (Add to Cart)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "add_to_cart")` | `#,##0` | Sessions adding >= 1 item to cart | `63,056` |
| **Funnel Stage 5 (Initiate Checkout)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "initiate_checkout")` | `#,##0` | Sessions proceeding to checkout screen | `58,553` |
| **Funnel Stage 6 (Order Confirmed)** | `CALCULATE(DISTINCTCOUNT('fct_events'[session_id]), 'fct_events'[event_type] = "order_confirmed")` | `#,##0` | Sessions confirming order placement | `50,000` |
| **Session Conversion Rate %** | `DIVIDE([Funnel Stage 6 (Order Confirmed)], [Total Sessions], 0)` | `0.00%` | Total Sessions | `27.78%` |
| **Cart to Checkout Conversion %** | `DIVIDE([Funnel Stage 5 (Initiate Checkout)], [Funnel Stage 4 (Add to Cart)], 0)` | `0.00%` | Add to Cart sessions | `92.86%` |
| **Checkout to Order Conversion %** | `DIVIDE([Funnel Stage 6 (Order Confirmed)], [Funnel Stage 5 (Initiate Checkout)], 0)` | `0.00%` | Initiate Checkout sessions | `85.39%` |
| **Checkout Abandonment Rate %** | `DIVIDE([Funnel Stage 5 (Initiate Checkout)] - [Funnel Stage 6 (Order Confirmed)], [Funnel Stage 5 (Initiate Checkout)], 0)` | `0.00%` | Initiate Checkout sessions | `14.61%` |
| **GMV per Session** | `DIVIDE([Delivered Revenue (GMV)], [Total Sessions], 0)` | `"₹"#,##0.00` | Total Sessions | `₹169.57` |

---

## 6. Delivery Operations

**Display Folder:** `_Delivery Operations`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Avg Delivery Time (mins)** | `CALCULATE(AVERAGE('fct_orders'[delivery_time_minutes]), 'fct_orders'[order_status] = "delivered", NOT(ISBLANK('fct_orders'[delivery_time_minutes])))` | `0.0` | Eligible delivered orders (`45,516`) | `41.5 mins` (`41.46`) |
| **Median Delivery Time (mins)** | `CALCULATE(MEDIAN('fct_orders'[delivery_time_minutes]), 'fct_orders'[order_status] = "delivered", NOT(ISBLANK('fct_orders'[delivery_time_minutes])))` | `0.0` | Eligible delivered orders (`45,516`) | `41.0 mins` |
| **SLA Delivery Under 45m %** | `VAR EligibleDelivered = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered", NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) VAR Under45Count = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered", 'fct_orders'[delivery_time_minutes] <= 45, NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) RETURN DIVIDE(Under45Count, EligibleDelivered, 0)` | `0.00%` | Eligible delivered orders (`26,552 / 45,516`) | `58.34%` |
| **Extreme Delivery Delay Over 60m %** | `VAR EligibleDelivered = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered", NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) VAR Over60Count = CALCULATE(COUNTROWS('fct_orders'), 'fct_orders'[order_status] = "delivered", 'fct_orders'[delivery_time_minutes] > 60, NOT(ISBLANK('fct_orders'[delivery_time_minutes]))) RETURN DIVIDE(Over60Count, EligibleDelivered, 0)` | `0.00%` | Eligible delivered orders (`4,780 / 45,516`) | `10.50%` |

---

## 7. Experimentation (A/B Testing)

**Display Folder:** `_Experimentation`

| Metric Name | DAX Expression | Format | Denominator / Filter Context | Production Baseline |
| :--- | :--- | :--- | :--- | :--- |
| **Assigned Users** | `SUM('agg_experiment_results'[assigned_users])` | `#,##0` | Pre-aggregated distinct users allocated across variants | `10,000` (across 2 tests) |
| **Converted Experiment Users** | `SUM('agg_experiment_results'[converted_users])` | `#,##0` | Distinct assigned users with `order_timestamp >= assigned_at` | `7,764` |
| **Experiment Conversion Rate %** | `DIVIDE([Converted Experiment Users], [Assigned Users], 0)` | `0.00%` | Assigned Users in active filter scope | `77.64%` |
| **Control Conversion Rate %** | `CALCULATE([Experiment Conversion Rate %], 'agg_experiment_results'[variant] = "control")` | `0.00%` | Control variant assigned users (`EXP_CHECKOUT`: `76.90%`, `EXP_FEE`: `78.19%`) | `77.54%` combined |
| **Treatment Conversion Rate %** | `CALCULATE([Experiment Conversion Rate %], 'agg_experiment_results'[variant] = "treatment")` | `0.00%` | Treatment variant assigned users (`EXP_CHECKOUT`: `77.71%`, `EXP_FEE`: `77.77%`) | `77.74%` combined |
| **Absolute Conversion Difference %** | `[Treatment Conversion Rate %] - [Control Conversion Rate %]` | `+0.00%;-0.00%;0.00%` | `EXP_CHECKOUT`: `+0.81%` / `EXP_FEE`: `-0.42%` | Experiment-level |
| **Relative Uplift %** | `DIVIDE([Absolute Conversion Difference %], [Control Conversion Rate %], 0)` | `+0.00%;-0.00%;0.00%` | Control Conversion Rate % | Experiment-level |

---

## 8. Time Intelligence

**Display Folder:** `_Time Intelligence`

| Metric Name | DAX Expression | Format | Description / Date Context |
| :--- | :--- | :--- | :--- |
| **Delivered GMV MTD** | `TOTALMTD([Delivered Revenue (GMV)], 'dim_date'[Date])` | `"₹"#,##0.00` | Month-to-date cumulative GMV using `dim_date[Date]` |
| **Delivered GMV YTD** | `TOTALYTD([Delivered Revenue (GMV)], 'dim_date'[Date])` | `"₹"#,##0.00` | Year-to-date cumulative GMV using `dim_date[Date]` |
| **Delivered GMV Prior Month** | `CALCULATE([Delivered Revenue (GMV)], PREVIOUSMONTH('dim_date'[Date]))` | `"₹"#,##0.00` | Realized GMV in preceding calendar month |
| **Delivered GMV MoM Growth %** | `VAR Cur = [Delivered Revenue (GMV)] VAR Pri = [Delivered GMV Prior Month] RETURN DIVIDE(Cur - Pri, Pri, 0)` | `+0.00%;-0.00%;0.00%` | Month-over-month % growth in delivered GMV |
| **Placed Orders Prior Month** | `CALCULATE([Placed Orders], PREVIOUSMONTH('dim_date'[Date]))` | `#,##0` | Total placed orders in preceding calendar month |
| **Placed Orders MoM Growth %** | `VAR Cur = [Placed Orders] VAR Pri = [Placed Orders Prior Month] RETURN DIVIDE(Cur - Pri, Pri, 0)` | `+0.00%;-0.00%;0.00%` | Month-over-month % growth in placed order volume |
