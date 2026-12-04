# BitePulse — Data Dictionary & Entity Catalog

> [!NOTE]
> **Synthetic Data Statement**: All data within the BitePulse platform is synthetically generated via deterministic algorithms (`random.seed(42)`). No actual customer records, proprietary commercial data, or real-world PII exist within this project.

This document specifies the technical schema, field types, constraints, table grains, and business definitions for both the raw extraction files (`data/raw/`) and the processed analytical datasets (`data/processed/`) covering the period **January 1, 2025 to December 31, 2025 (IST / Local Time)**.

---

## Storage Architecture: Raw vs. Processed Layers

- **`data/raw/` (Immutable Raw Extraction Dump):**
  Raw CSV extraction files exactly as produced by the data generation engine. Read-only, preserved in its original form without alteration.
- **`data/processed/` (Normalized Analytical Parquet & CSV):**
  Cleaned, validated, strongly-typed files available in columnar Apache Parquet (`.parquet`, Snappy compressed) and clean tabular CSV (`.csv`, UTF-8). Contains enriched analytical derived fields (cohorts, calendar keys, commission metrics).
- **`data/processed/quarantine/` (Quarantined Records):**
  Houses any records that violate schema constraints, relational integrity, or financial formulas with explicit audit reasons.

---

## 1. `users` (`dim_users`)
- **Description:** Registered customer accounts, acquisition attribution, and operating geography.
- **Table Grain:** 1 row per registered customer.
- **Raw Volume:** 15,000 rows (`data/raw/users.csv`).
- **Processed Volume:** 15,000 rows (`data/processed/users.parquet`, `data/processed/users.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | VARCHAR(10) | String | PRIMARY KEY | Unique customer identifier formatted as `USR-XXXXXX`. |
| `signup_timestamp` | VARCHAR | TIMESTAMP | NOT NULL | Account creation date and time (`YYYY-MM-DD HH:MM:SS`) between 2025-01-01 and 2025-12-31 18:00:00. |
| `signup_date` | *Derived* | DATE / String | NOT NULL | Extracted calendar date (`YYYY-MM-DD`). |
| `signup_cohort_month` | *Derived* | String | NOT NULL | Acquisition cohort month (`YYYY-MM`) for retention matrix analysis. |
| `acquisition_channel` | VARCHAR(50) | String | NOT NULL | Marketing source: `Organic`, `Google Search`, `Instagram Ads`, `Referral`, `YouTube Promo`, `Partner Affiliate`. |
| `city` | VARCHAR(50) | String | NOT NULL | Primary metro market: `Bengaluru`, `Mumbai`, `Delhi NCR`, `Hyderabad`, `Chennai`, `Kolkata`, `Pune`. |
| `device_family` | VARCHAR(20) | String | NOT NULL | Primary mobile platform: `Android` (~68%), `iOS` (~27%), `Web` (~5%). |

---

## 2. `restaurants` (`dim_restaurants`)
- **Description:** Onboarded food-delivery merchant partner locations.
- **Table Grain:** 1 row per merchant partner kitchen.
- **Raw Volume:** 350 rows (`data/raw/restaurants.csv`).
- **Processed Volume:** 350 rows (`data/processed/restaurants.parquet`, `data/processed/restaurants.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `restaurant_id` | VARCHAR(10) | String | PRIMARY KEY | Unique merchant identifier formatted as `RST-XXXXX`. |
| `restaurant_name` | VARCHAR(100) | String | NOT NULL | Realistic trading commercial name of the restaurant partner. |
| `city` | VARCHAR(50) | String | NOT NULL | Operating metro market corresponding to customer delivery zones. |
| `cuisine_type` | VARCHAR(50) | String | NOT NULL | Primary culinary vertical: `North Indian`, `Biryani`, `South Indian`, `Chinese`, `Fast Food & Burgers`, `Pizza & Italian`, `Desserts & Bakery`, `Healthy & Salads`, `Mughlai`. |
| `pricing_tier` | VARCHAR(5) | String | NOT NULL | Price point tier: `$` (Budget), `$$` (Mid-Range), `$$$` (Premium). |
| `commission_rate` | NUMERIC(4,3) | Float64 | NOT NULL | BitePulse platform commission percentage taken from merchant (e.g. `0.150` to `0.250`). |
| `average_rating` | NUMERIC(3,2) | Float64 | NOT NULL | Aggregate customer review rating (between 3.20 and 4.90). |
| `is_active` | VARCHAR | Boolean | NOT NULL | Operational status (`True` = actively accepting orders, `False` = inactive/churned). |

---

## 3. `menu_items` (`dim_menu_items`)
- **Description:** Dishes and items available on restaurant menus.
- **Table Grain:** 1 row per menu item per restaurant.
- **Raw Volume:** 5,000 rows (`data/raw/menu_items.csv`).
- **Processed Volume:** 5,000 rows (`data/processed/menu_items.parquet`, `data/processed/menu_items.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `item_id` | VARCHAR(10) | String | PRIMARY KEY | Unique menu dish identifier formatted as `ITM-XXXXXX`. |
| `restaurant_id` | VARCHAR(10) | String | FOREIGN KEY | Associated merchant identifier (`restaurants.restaurant_id`). |
| `item_name` | VARCHAR(100) | String | NOT NULL | Title of the culinary dish. |
| `item_category` | VARCHAR(50) | String | NOT NULL | Menu classification: `Mains`, `Appetizers`, `Beverages`, `Desserts`. |
| `price` | NUMERIC(8,2) | Float64 | NOT NULL | Retail unit price in INR (₹20.00 to ₹750.00). Positive value. |
| `is_vegetarian` | VARCHAR | Boolean | NOT NULL | Dietary indicator (`True` if vegetarian, `False` otherwise). |

---

## 4. `sessions` (`fct_sessions`)
- **Description:** User interaction and browsing sessions on the app or web portal.
- **Table Grain:** 1 row per continuous browsing session.
- **Raw Volume:** 180,000 rows (`data/raw/sessions.csv`).
- **Processed Volume:** 180,000 rows (`data/processed/sessions.parquet`, `data/processed/sessions.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `session_id` | VARCHAR(10) | String | PRIMARY KEY | Unique browsing session identifier formatted as `SES-XXXXXX`. |
| `user_id` | VARCHAR(10) | String | FOREIGN KEY | Associated customer identifier (`users.user_id`). |
| `session_start` | VARCHAR | TIMESTAMP | NOT NULL | Timestamp when session started ($\ge \text{user signup}$). |
| `session_end` | VARCHAR | TIMESTAMP | NOT NULL | Timestamp when session ended ($\le \text{2025-12-31 23:59:59}$). |
| `session_date` | *Derived* | DATE / String | NOT NULL | Extracted session calendar date (`YYYY-MM-DD`). |
| `session_hour` | *Derived* | Int64 | NOT NULL | Hour of day (0 to 23) for meal-time peak analysis. |
| `duration_seconds` | INTEGER | Int64 | NOT NULL | Elapsed duration in seconds ($\text{session\_end} - \text{session\_start}$). |
| `platform` | VARCHAR(20) | String | NOT NULL | Runtime operating system: `Android`, `iOS`, `Web`. |
| `referrer_medium` | VARCHAR(50) | String | NOT NULL | Inbound traffic source: `Direct`, `Push Notification`, `Organic Search`, `Social Media Ad`, `Promotional SMS`, `Email`. |
| `is_bounce` | VARCHAR | Boolean | NOT NULL | True if session had only 1 interaction (`app_open`) and duration $< 30$ seconds. |

---

## 5. `events` (`fct_events`)
- **Description:** Granular behavioral clickstream events within sessions.
- **Table Grain:** 1 row per individual telemetry event.
- **Raw Volume:** 1,236,485 rows (`data/raw/events.csv`).
- **Processed Volume:** 1,236,485 rows (`data/processed/events.parquet`, `data/processed/events.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `event_id` | VARCHAR(12) | String | PRIMARY KEY | Unique telemetry event identifier formatted as `EVT-XXXXXXXX`. |
| `session_id` | VARCHAR(10) | String | FOREIGN KEY | Session during which action occurred (`sessions.session_id`). |
| `user_id` | VARCHAR(10) | String | FOREIGN KEY | User initiating the action (`users.user_id`). |
| `event_timestamp` | VARCHAR | TIMESTAMP | NOT NULL | Precise timestamp satisfying: $\text{session\_start} \le \text{event\_timestamp} \le \text{session\_end}$. |
| `event_date` | *Derived* | DATE / String | NOT NULL | Extracted event date (`YYYY-MM-DD`). |
| `event_type` | VARCHAR(50) | String | NOT NULL | Action category: `app_open`, `search_restaurant`, `view_restaurant`, `view_menu_item`, `add_to_cart`, `remove_from_cart`, `initiate_checkout`, `apply_coupon`, `order_confirmed`. |
| `screen_name` | VARCHAR(50) | String | NOT NULL | App view context: `Home`, `Search`, `RestaurantPage`, `Cart`, `Checkout`, `OrderTracking`. |
| `restaurant_id` | VARCHAR(10) | String / Null | NULLABLE FK | Contextual restaurant partner if on a merchant storefront or checkout view. |
| `item_id` | VARCHAR(10) | String / Null | NULLABLE FK | Contextual dish identifier if action was item view or cart modification. |

---

## 6. `orders` (`fct_orders`)
- **Description:** Completed, cancelled, and refunded customer purchase transactions.
- **Table Grain:** 1 row per order placed.
- **Raw Volume:** 50,000 rows (`data/raw/orders.csv`).
- **Processed Volume:** 50,000 rows (`data/processed/orders.parquet`, `data/processed/orders.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `order_id` | VARCHAR(10) | String | PRIMARY KEY | Unique transaction identifier formatted as `ORD-XXXXXX`. |
| `session_id` | VARCHAR(10) | String | FOREIGN KEY | Browsing session in which order was submitted (`sessions.session_id`). |
| `user_id` | VARCHAR(10) | String | FOREIGN KEY | Customer placing the order (`users.user_id`). |
| `restaurant_id` | VARCHAR(10) | String | FOREIGN KEY | Partner merchant fulfilling the order (`restaurants.restaurant_id`). |
| `order_timestamp` | VARCHAR | TIMESTAMP | NOT NULL | Order placement timestamp within session duration. |
| `delivery_timestamp` | VARCHAR | TIMESTAMP / Null | NULLABLE | Actual delivery completion time. Populated for `delivered` and `refunded` orders; `NULL` for cancelled orders. |
| `order_date` | *Derived* | DATE / String | NOT NULL | Calendar date of order placement (`YYYY-MM-DD`). |
| `order_month` | *Derived* | String | NOT NULL | Calendar month of order placement (`YYYY-MM`). |
| `order_hour` | *Derived* | Int64 | NOT NULL | Hour of day of order placement (0 to 23). |
| `order_status` | VARCHAR(30) | String | NOT NULL | Terminal state: `delivered`, `cancelled_by_user`, `cancelled_by_restaurant`, `refunded`. |
| `is_delivered` | *Derived* | Boolean | NOT NULL | True if `order_status == 'delivered'`. |
| `is_cancelled` | *Derived* | Boolean | NOT NULL | True if status in (`cancelled_by_user`, `cancelled_by_restaurant`). |
| `is_refunded` | *Derived* | Boolean | NOT NULL | True if `order_status == 'refunded'`. |
| `subtotal_amount` | NUMERIC(10,2)| Float64 | NOT NULL | Cumulative food item cost in INR ($\sum \text{item\_subtotals}$). |
| `delivery_fee` | NUMERIC(6,2) | Float64 | NOT NULL | Logistics charge in INR (₹0.00, ₹29.00, ₹39.00, ₹49.00). |
| `discount_amount` | NUMERIC(6,2) | Float64 | NOT NULL | Promotional savings applied via coupon (strictly $< \text{subtotal\_amount}$). |
| `tip_amount` | NUMERIC(6,2) | Float64 | NOT NULL | Voluntary courier tip. |
| `total_amount` | NUMERIC(10,2)| Float64 | NOT NULL | Final charged customer amount: $\text{subtotal} + \text{fee} - \text{discount} + \text{tip}$. Positive value. |
| `platform_commission`| *Derived* | Float64 | NOT NULL | Platform net commission: $\text{subtotal} \times \text{commission\_rate}$ for delivered orders; 0.00 for cancelled. |
| `payment_method` | VARCHAR(30) | String | NOT NULL | Payment instrument: `UPI`, `Credit Card`, `Debit Card`, `Digital Wallet`, `Cash on Delivery`. |
| `delivery_time_minutes`| VARCHAR | Int64 / Null | NULLABLE | Transit duration in minutes (18 to 65 mins for delivered orders). `NULL` for cancelled orders. |

---

## 7. `order_items` (`fct_order_items`)
- **Description:** Line items composing each placed order.
- **Table Grain:** 1 row per menu item entry within an order.
- **Raw Volume:** 115,952 rows (`data/raw/order_items.csv`).
- **Processed Volume:** 115,952 rows (`data/processed/order_items.parquet`, `data/processed/order_items.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `order_item_id` | VARCHAR(11) | String | PRIMARY KEY | Unique line-item identifier formatted as `ORI-XXXXXXX`. |
| `order_id` | VARCHAR(10) | String | FOREIGN KEY | Parent order identifier (`orders.order_id`). |
| `item_id` | VARCHAR(10) | String | FOREIGN KEY | Catalog dish identifier (`menu_items.item_id`). Strictly belongs to fulfilling restaurant. |
| `quantity` | INTEGER | Int64 | NOT NULL | Number of units ordered ($\ge 1$, typically 1 to 4). |
| `unit_price` | NUMERIC(8,2) | Float64 | NOT NULL | Historical item price in INR at moment of order placement. |
| `item_subtotal` | NUMERIC(10,2)| Float64 | NOT NULL | Computed line total in INR: $\text{quantity} \times \text{unit\_price}$. |

---

## 8. `experiment_assignments` (`fct_experiment_assignments`)
- **Description:** Randomized controlled trial (A/B testing) user cohort assignments.
- **Table Grain:** 1 row per user experiment assignment.
- **Raw Volume:** 10,000 rows (`data/raw/experiment_assignments.csv`).
- **Processed Volume:** 10,000 rows (`data/processed/experiment_assignments.parquet`, `data/processed/experiment_assignments.csv`).

| Column Name | Raw Type | Processed Type | Constraint | Description |
| :--- | :--- | :--- | :--- | :--- |
| `assignment_id` | VARCHAR(10) | String | PRIMARY KEY | Unique assignment record formatted as `EXP-XXXXXX`. |
| `user_id` | VARCHAR(10) | String | FOREIGN KEY | Target user identifier (`users.user_id`). |
| `experiment_id` | VARCHAR(50) | String | NOT NULL | Campaign tracking key: `EXP_CHECKOUT_ONE_CLICK`, `EXP_DYNAMIC_DELIVERY_FEE`. |
| `experiment_name` | VARCHAR(100) | String | NOT NULL | Human-readable title of the A/B testing campaign. |
| `variant` | VARCHAR(20) | String | NOT NULL | Branch allocation: `control` (50%) or `treatment` (50%). |
| `assigned_at` | VARCHAR | TIMESTAMP | NOT NULL | Timestamp when user was exposed ($\ge \text{user signup}$ and $\le \text{2025-12-31}$). |
| `assigned_date` | *Derived* | DATE / String | NOT NULL | Calendar date of exposure (`YYYY-MM-DD`). |

---

## 9. `dim_date` (Power BI Calendar Dimension)
- **Description:** Conformed daily calendar dimension spanning **2025-01-01 to 2025-12-31** generated via Power Query M (`dim_date` partition).
- **Table Grain:** 1 row per calendar date (365 rows).
- **Key Columns:** `Date` (Primary Key), `DateKey` (`YYYYMMDD` int), `Year`, `QuarterNumber`, `Quarter`, `YearQuarter`, `MonthNumber`, `MonthName`, `MonthShort`, `YearMonth` (`YYYY-MM`, sorted by `YearMonthSort`), `DayOfMonth`, `DayOfWeekNumber`, `DayOfWeekName` (sorted by `DayOfWeekNumber`), `DayOfWeekShort`, `IsWeekend`, `IsWeekday`.

---

## 10. PostgreSQL Analytical Serving Views (`analytics` Schema)

Defined in [`sql/schema/01_create_warehouse_schema.sql`](../sql/schema/01_create_warehouse_schema.sql) and imported directly into the Power BI semantic model via Power Query M:

| View Name | Grain | Rows | Key Columns | Purpose |
| :--- | :--- | :---: | :--- | :--- |
| **`v_customer_cohort_retention`** *(alias: `customer_cohort_retention`)* | `(cohort_month, activity_month)` | 78 | `cohort_month`, `activity_month`, `cohort_age_months`, `cohort_age_label`, `cohort_size`, `retained_users`, `retention_rate`, `retention_rate_pct` | Monthly retention matrix (`M0`–`M11`) based on `dim_users.signup_cohort_month` and distinct ordering users. |
| **`agg_customer_rfm`** | 1 row / registered user | 15,000 | `user_id`, `snapshot_date`, `last_delivered_order_date`, `recency_days`, `frequency`, `monetary_value`, `r_score`, `f_score`, `m_score`, `rfm_score`, `rfm_score_group`, `rfm_segment` | Quintile RFM scoring as of `2025-12-31` across 12,126 delivered buyers plus 2,874 `Unclassified (No Delivered Orders)`. |
| **`agg_conversion_funnel`** | 1 row / funnel stage | 7 | `stage_order`, `stage_name`, `event_type`, `distinct_sessions`, `non_sequential_sessions`, `total_events`, `conversion_from_app_open_pct`, `step_conversion_pct`, `step_drop_off_pct` | Sequential session funnel (`1. App Open` $\to$ `7. Order Confirmed`) respecting event timestamp order and excluding optional `apply_coupon`. |
| **`agg_experiment_results`** | 1 row / `(experiment_id, variant)` | 4 | `experiment_id`, `experiment_name`, `variant`, `assigned_users`, `converted_users`, `conversion_rate`, `conversion_rate_pct`, `conversion_difference_pp`, `z_statistic`, `p_value`, `statistical_significance` | Post-exposure A/B conversion rates (`order_timestamp >= assigned_at`), percentage-point lift, two-proportion $z$-score, and two-tailed $p$-value. |

### Disconnected Semantic Model Helper Tables (`model.bim`)
- **`_Measures`:** Dedicated measure container table holding 70+ formatted DAX measures grouped into display folders (`_Executive KPIs`, `_Customer Analytics`, `_Restaurant & Menu`, `_Funnel & Engagement`, `_Delivery Operations`, `_Experimentation`, `_Time Intelligence`, `_Customer Lifecycle & Retention`).
- **`Cancellation Categories`:** Calculated `DATATABLE` helper (`"User"`, `"Restaurant"`) powering visual-specific cancellation attribution and operational SLA cards.
