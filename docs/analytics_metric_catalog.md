# BitePulse — Analytics Metric Catalog & Business Intelligence Contracts

> [!NOTE]
> **Synthetic Data Statement**: All data within the BitePulse platform is synthetically generated via deterministic algorithms (`random.seed(42)`). The metrics and statistical analyses model realistic consumer app distributions and food-delivery marketplace economics for January 1, 2025 to December 31, 2025.

---

## 1. Overview & Principles

This metric catalog establishes the formal mathematical definitions, inclusion/exclusion criteria, grains, and SQL calculation contracts for the BitePulse product analytics suite. Every analytical query in `sql/analysis/` adheres strictly to these contracts.

### Core Governance Principles:
1. **Gross Demand vs. Realized GMV:** Inbound purchase intent (**Placed Revenue**) is never conflated with realized mercantile turnover (**Delivered Revenue / GMV**).
2. **Explicit Denominators:** Every rate, percentage, or average specifies an explicit, documented denominator (e.g., total sessions vs. checkout sessions; registered users vs. ordering users).
3. **Paise Precision Financials:** All monetary metrics are calculated using exact decimal arithmetic (`NUMERIC(10,2)` or `NUMERIC(8,2)`), never floating-point types (`FLOAT`/`DOUBLE PRECISION`).
4. **Anti-Fan-Out Joins:** Clickstream telemetry, orders, and order items exist at different relational grains. Aggregations pre-group at the respective grain or join via primary keys before summing to prevent Cartesian amplification.
5. **Rigorous Experimentation:** Conversion differences in A/B testing are evaluated via two-proportion hypothesis tests ($z$-score and $p$-value). Causal claims are prohibited without meeting statistical significance thresholds ($\alpha = 0.05$).

---

## 2. Metric Specifications by Domain

### A. Executive Business Performance

#### A.1 Placed Orders
- **Business Definition:** Total number of order transactions submitted by customers across the platform.
- **Grain:** Order level (`analytics.fct_orders`).
- **SQL Formula:** `COUNT(order_id)`
- **Numerator / Denominator:** Count of all order records (no denominator).
- **Inclusion / Exclusion:** Includes all terminal statuses (`delivered`, `cancelled_by_user`, `cancelled_by_restaurant`, `refunded`).
- **Benchmark Value (2025):** **50,000 orders**.

#### A.2 Delivered Orders
- **Business Definition:** Orders successfully fulfilled and delivered to customer doorsteps.
- **Grain:** Order level.
- **SQL Formula:** `COUNT(order_id) FILTER (WHERE order_status = 'delivered')`
- **Inclusion / Exclusion:** Strictly `order_status = 'delivered'`. Excludes cancellations and refunded orders.
- **Benchmark Value (2025):** **45,516 orders** (91.03% fulfillment rate).

#### A.3 Placed Gross Subtotal (Gross Inbound Demand)
- **Business Definition:** Total food and beverage catalog value of all submitted orders before cancellations or discounts.
- **Grain:** Currency in INR.
- **SQL Formula:** `SUM(subtotal_amount)`
- **Inclusion / Exclusion:** Includes all 50,000 orders.
- **Benchmark Value (2025):** **INR 33,527,479.00**.

#### A.4 Delivered Revenue (Realized GMV)
- **Business Definition:** The realized gross merchandise value of food successfully delivered to customers. Basis for merchant settlements and platform monetization.
- **Grain:** Currency in INR.
- **SQL Formula:** `SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered')`
- **Inclusion / Exclusion:** Strictly `order_status = 'delivered'`. Cancelled orders (₹2,347,283.50) and refunded orders (₹657,298.50) are excluded.
- **Benchmark Value (2025):** **INR 30,522,897.00**.

#### A.5 Customer Billed Amount (Total Cash Inflow)
- **Business Definition:** Total cash collected from customers, reflecting gross food subtotal plus delivery fee plus courier tip minus promotional discounts.
- **Grain:** Currency in INR.
- **SQL Formula:** `SUM(total_amount)`
- **Formula Identity:** `total_amount = subtotal_amount + delivery_fee - discount_amount + tip_amount`
- **Inclusion / Exclusion:** Sum across all placed orders.
- **Benchmark Value (2025):** **INR 33,792,554.85** (Delivered: ₹30,761,482.90; Cancelled: ₹2,366,174.40; Refunded: ₹664,897.55).

#### A.6 Platform Commission Revenue
- **Business Definition:** Net revenue earned by BitePulse from restaurant partner commissions on fulfilled food delivery.
- **Grain:** Currency in INR.
- **SQL Formula:** `SUM(platform_commission)`
- **Contract Rule:** Calculated as `subtotal_amount * commission_rate` for delivered orders; strictly `₹0.00` for cancelled or refunded orders.
- **Benchmark Value (2025):** **INR 6,077,750.46** (Effective take rate: 19.91% of delivered GMV).

#### A.7 Average Order Value (AOV)
- **Business Definition:** Average food basket subtotal per successfully delivered order.
- **Grain:** Ratio (INR / delivered order).
- **SQL Formula:**
  ```sql
  ROUND(SUM(subtotal_amount) FILTER (WHERE order_status = 'delivered') / 
        NULLIF(COUNT(order_id) FILTER (WHERE order_status = 'delivered'), 0), 2)
  ```
- **Explicit Denominator:** Delivered orders count (45,516).
- **Benchmark Value (2025):** **INR 670.60**.

#### A.8 Cancellation & Refund Rates
- **User Cancellation Rate:** `COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_user') / COUNT(order_id) * 100` $\to$ **4.44%** (2,221 orders).
- **Restaurant Cancellation Rate:** `COUNT(order_id) FILTER (WHERE order_status = 'cancelled_by_restaurant') / COUNT(order_id) * 100` $\to$ **2.55%** (1,277 orders).
- **Refund Rate:** `COUNT(order_id) FILTER (WHERE order_status = 'refunded') / COUNT(order_id) * 100` $\to$ **1.97%** (986 orders).
- **Overall Defect / Failure Rate:** Total non-delivered orders / Placed orders $\to$ **8.97%** (4,484 orders).

---

### B. Restaurant and Menu Performance

#### B.1 Restaurant Delivered GMV & Commission Contribution
- **Grain:** Restaurant partner (`dim_restaurants.restaurant_id`).
- **SQL Metrics:**
  - `Delivered Orders`: `COUNT(o.order_id) FILTER (WHERE o.order_status = 'delivered')`
  - `Delivered GMV`: `SUM(o.subtotal_amount) FILTER (WHERE o.order_status = 'delivered')`
  - `Commission Earned`: `SUM(o.platform_commission)`
  - `Commission Contribution %`: `SUM(o.platform_commission) / TOTAL_COMMISSION * 100`
- **Inclusion / Exclusion:** All 350 merchant partners. Active and inactive partners distinguished via `is_active`.

#### B.2 Cuisine and City Performance
- **Grain:** `(city, cuisine_type)`.
- **SQL Metrics:** Order volume, Delivered GMV, Average merchant rating, Average delivery fee collected, Take-rate percentage.

#### B.3 Menu Item Sales & Units
- **Grain:** Menu dish (`dim_menu_items.item_id`).
- **SQL Metrics:**
  - `Units Placed`: `SUM(oi.quantity)`
  - `Units Delivered`: `SUM(oi.quantity) FILTER (WHERE o.order_status = 'delivered')`
  - `Delivered Item Sales`: `SUM(oi.item_subtotal) FILTER (WHERE o.order_status = 'delivered')`
  - `Category Dense Rank`: `DENSE_RANK() OVER (PARTITION BY m.item_category ORDER BY delivered_item_sales DESC)`
- **Join Rule:** Must join `fct_order_items oi` to `fct_orders o` ON `oi.order_id = o.order_id` to evaluate order fulfillment status.

---

### C. Customer Intelligence & Lifecycle

#### C.1 New vs. Repeat Customers
- **Grain:** Customer (`dim_users.user_id`).
- **Definitions:**
  - `New / First-Time Buyer`: User with exactly 1 placed order in the analysis period.
  - `Repeat Customer`: User with $\ge 2$ placed orders in the analysis period.
  - `Non-Purchaser`: Registered user with 0 placed orders in 2025.
- **SQL Formula:**
  ```sql
  CASE 
      WHEN order_count = 0 OR order_count IS NULL THEN 'Non-Purchaser'
      WHEN order_count = 1 THEN 'Single-Order Customer'
      ELSE 'Repeat Customer'
  END
  ```
- **Benchmark Value (2025):** Total Users: 15,000; Ordering: 12,494; Single-Order: 3,886 (31.1%); Repeat: 8,608 (68.9%); Non-Purchasers: 2,506 (16.7%).

#### C.2 Customer RFM Segmentation
- **Analysis Window Reference Point:** `2025-12-31 23:59:59` (calendar close).
- **Dimensions:**
  1. **Recency ($R$):** Days elapsed since customer's most recent order timestamp:
     $$\text{recency\_days} = \text{DATE\_PART}('day', \text{'2025-12-31 23:59:59'} - \max(t_{\text{order}}))$$
     Quintile score: `NTILE(5) OVER (ORDER BY recency_days DESC)` (Lower elapsed days $\implies$ higher score 5).
  2. **Frequency ($F$):** Total lifetime orders in 2025:
     $$\text{frequency} = \text{COUNT}(\text{order\_id})$$
     Quintile score: `NTILE(5) OVER (ORDER BY frequency ASC)`.
  3. **Monetary ($M$):** Total gross subtotal spent in 2025:
     $$\text{monetary} = \text{SUM}(\text{subtotal\_amount})$$
     Quintile score: `NTILE(5) OVER (ORDER BY monetary ASC)`.
- **Segment Assignment Matrix:**
  - `Champions`: $R \ge 4$, $F \ge 4$, $M \ge 4$
  - `Loyal Customers`: $R \ge 3$, $F \ge 3$
  - `Potential Loyalists`: $R \ge 4$, $F \in [2, 3]$
  - `Recent Customers`: $R \ge 4$, $F = 1$
  - `At Risk`: $R \in [2, 3]$, $F \ge 3$
  - `Hibernating`: $R \le 2$, $F \le 2$
  - `About to Sleep / Churned`: All other ordering profiles.

#### C.3 Monthly Customer Retention Cohort Analysis
- **Cohort Grouping:** `dim_users.signup_cohort_month` (`2025-01` through `2025-12`).
- **Cohort Size ($M_0$):** Total users registered in that signup month.
- **Activity Month Index ($M_N$):** Elapsed calendar months between user signup and order placement:
  $$\text{month\_number} = (\text{order\_year} - \text{signup\_year}) \times 12 + (\text{order\_month} - \text{signup\_month})$$
- **Retention Rate ($M_N$):**
  $$\text{Retention Rate} = \frac{\text{Distinct users ordering in Month } M_N}{\text{Total registered users in Cohort } M_0} \times 100\%$$
- **Index Boundary:** $0 \le \text{month\_number} \le 11$.

---

### D. Funnel and Session Analytics

#### D.1 Bounce Rate
- **Business Definition:** Percentage of browsing sessions where user engaged in only a single interaction (`app_open`) and exited in under 30 seconds.
- **Grain:** Session level (`analytics.fct_sessions`).
- **SQL Formula:** `COUNT(session_id) FILTER (WHERE is_bounce) / COUNT(session_id) * 100`
- **Benchmark Value (2025):** **14.43%** (25,981 bounce sessions out of 180,000 total sessions).

#### D.2 Behavioral Conversion Funnel
- **Telemetry Event Chain:**
  1. `app_open`: 180,000 sessions (100.0%)
  2. `view_restaurant`: 136,307 sessions (75.73%)
  3. `search_restaurant`: 131,836 sessions (73.24%)
  4. `view_menu_item`: 103,572 sessions (57.54%)
  5. `add_to_cart`: 63,056 sessions (35.03%)
  6. `initiate_checkout`: 58,553 sessions (32.53%)
  7. `order_confirmed`: 50,000 sessions (27.78%)
- **Stage Conversion Ratios:**
  - **Overall Session-to-Order Conversion:** $50,000 / 180,000 = \mathbf{27.78\%}$.
  - **View-to-Cart Conversion:** $63,056 / 136,307 = \mathbf{46.26\%}$.
  - **Cart-to-Checkout Conversion:** $58,553 / 63,056 = \mathbf{92.86\%}$.
  - **Checkout-to-Order Conversion:** $50,000 / 58,553 = \mathbf{85.39\%}$.
  - **Checkout Abandonment Rate:** $(58,553 - 50,000) / 58,553 = \mathbf{14.61\%}$.

#### D.3 Session-to-Order Attribution
- **Linkage:** Direct relational join on `orders.session_id = sessions.session_id`.
- **Anti-Fan-Out Guarantee:** Exactly 1 order per converting session (50,000 converting sessions produce exactly 50,000 orders). Zero converting sessions produce multiple orders.

---

### E. Delivery & Operational Performance

#### E.1 Delivery Duration SLA Distribution
- **Grain:** Fulfilled orders with non-null transit time (`delivery_time_minutes IS NOT NULL`).
- **Metrics:**
  - `Min Duration`: 18 minutes
  - `P25 Duration`: 30.0 minutes
  - `Median Duration (P50)`: 42.0 minutes
  - `P75 Duration`: 54.0 minutes
  - `P95 Duration`: 63.0 minutes
  - `Max Duration`: 75 minutes
  - `Average Duration`: 41.75 minutes
- **SLA Thresholds:**
  - Express Delivery ($\le 30$ mins): Orders delivered in under 30 minutes.
  - Standard Delivery (31–50 mins): Normal operating envelope.
  - Delayed Delivery ($> 50$ mins): Operational lag triggering customer support contacts and refund risks.

---

### F. Experimentation & A/B Testing

#### F.1 Experiment Campaigns Evaluated
1. `EXP_CHECKOUT_ONE_CLICK`: Evaluates whether a streamlined 1-click checkout reduces cart friction.
2. `EXP_DYNAMIC_DELIVERY_FEE`: Evaluates weather/peak surge dynamic delivery fees.

#### F.2 Eligibility & Attribution Contract
- **Sample Allocation:** 50% `control`, 50% `treatment`.
- **Eligibility:** Distinct user assigned once per experiment (`count(*) = count(DISTINCT user_id)`).
- **Post-Exposure Conversion:** Order placed by assigned user with `order_timestamp >= assigned_at`.

#### F.3 Statistical Hypothesis Testing Framework
- **Null Hypothesis ($H_0$):** $p_{\text{treatment}} - p_{\text{control}} = 0$.
- **Alternative Hypothesis ($H_1$):** $p_{\text{treatment}} - p_{\text{control}} \ne 0$ (Two-tailed).
- **Test Statistic ($z$-score):**
  $$z = \frac{\hat{p}_T - \hat{p}_C}{\sqrt{\hat{p}_{\text{pool}}(1 - \hat{p}_{\text{pool}})\left(\frac{1}{n_T} + \frac{1}{n_C}\right)}}$$
  where $\hat{p}_{\text{pool}} = \frac{x_T + x_C}{n_T + n_C}$.
- **Two-Tailed $p$-value:**
  $$p = 2 \times (1 - \Phi(|z|))$$
  Calculated via the numerically stable, symmetric Winitzki normal CDF approximation bounded strictly in $[0, 1]$.
- **Benchmark Experiment Outcomes (2025):**
  - `EXP_CHECKOUT_ONE_CLICK`: Control $76.90\%$ vs Treatment $77.71\%$ ($z = +0.685$, $p = 0.4934$). Fail to reject $H_0$.
  - `EXP_DYNAMIC_DELIVERY_FEE`: Control $78.19\%$ vs Treatment $77.77\%$ ($z = -0.354$, $p = 0.7237$). Fail to reject $H_0$.
- **Decision Rule:**
  - If $|z| \ge 1.96$ ($p \le 0.05$): Statistically significant difference observed at 95% confidence level.
  - If $|z| < 1.96$ ($p > 0.05$): Fail to reject $H_0$; observed difference is statistically indistinguishable from random noise.
- **Causal Disclaimer:** Synthetic data generated under randomized parameters; observed uplifts demonstrate analytical pipeline rigor rather than true real-world behavioral causality.
