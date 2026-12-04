# BitePulse — Business Rules & KPI Definitions

> [!NOTE]
> **Synthetic Data Statement**: All data within the BitePulse platform is synthetically generated via deterministic algorithms (`random.seed(42)`). The simulated experiments and conversion rates model plausible consumer distributions but do not establish real-world causal efficacy.

---

## 1. Core Financial & Operational Invariants

### 1.1 Integer Paise Financial Arithmetic
To prevent floating-point calculation drift across currency aggregations, all internal computations are conducted in integer paise ($1\text{ Rupee} = 100\text{ Paise}$) and rounded to two decimal places:

1. **Line-Item Invariant:**
   $$\text{item\_subtotal} = \text{round}(\text{quantity} \times \text{unit\_price}, 2)$$
2. **Order Subtotal Rollup Invariant:**
   $$\text{subtotal\_amount} = \sum_{i \in \text{order\_items}} \text{item\_subtotal}_i$$
   *Verified: 100% of the 50,000 orders reconcile exactly with their line items.*
3. **Total Amount Invariant:**
   $$\text{total\_amount} = \text{subtotal\_amount} + \text{delivery\_fee} - \text{discount\_amount} + \text{tip\_amount}$$
   - `total_amount` must always be strictly greater than ₹0.00.
   - `discount_amount` is strictly less than `subtotal_amount` (capped at maximum 60% of subtotal).
   - *Verified: 0 financial balance mismatches across all 50,000 generated orders.*

### 1.2 Placed Revenue vs. Delivered Revenue
Analytical models and dashboards must strictly distinguish between transaction initiation and final fulfillment:
- **Placed Revenue (Gross Inbound Demand):**
  $$\text{Placed Revenue} = \sum_{\text{All Orders}} \text{subtotal\_amount} = ₹33,527,479.00$$
  Reflects total purchase intent prior to merchant preparation or courier dispatch.
- **Delivered Revenue (Realized GMV):**
  $$\text{Realized GMV} = \sum_{\text{order\_status} = \text{'delivered'}} \text{subtotal\_amount} = ₹30,522,897.00$$
  Represents actual delivered merchandise value eligible for merchant settlement and net platform commission.
- **Net Platform Commission:**
  $$\text{Platform Commission} = \sum_{\text{order\_status} = \text{'delivered'}} (\text{subtotal\_amount} \times \text{commission\_rate})$$
  *(For cancelled or refunded orders, platform commission is set strictly to ₹0.00).*

### 1.3 Order Lifecycle & Status Rules
Orders progress through explicit, mutually exclusive lifecycle terminal states:

| Status | Occurrence | Delivery Timestamp | Delivery Minutes | Description |
| :--- | :---: | :---: | :---: | :--- |
| `delivered` | ~91.0% | Populated ($t_{\text{order}} + t_{\text{delivery\_mins}}$) | 18 – 65 mins | Successfully delivered to customer doorstep. |
| `cancelled_by_user` | ~4.5% | `NULL` | `NULL` | Customer cancelled within 5 minutes prior to merchant prep. |
| `cancelled_by_restaurant` | ~2.5% | `NULL` | `NULL` | Restaurant rejected order due to item stock-out or kitchen peak. |
| `refunded` | ~2.0% | Populated ($t_{\text{order}} + t_{\text{delivery\_mins}}$) | 35 – 75 mins | Delivered with delay/quality complaint resulting in full post-delivery refund. |

*Generator & ETL Invariant: An order is never labeled `delivered` without a valid, strictly positive delivery timestamp and delivery transit time.*

### 1.4 Order Basket Size & Line-Item Quantity Distributions
A critical domain distinction exists between **distinct menu items per basket** and **units ordered per line item**:

1. **Basket Size (Distinct Line Items per Order):**
   - 1 distinct line item: 12,375 orders (**24.75%**)
   - 2 distinct line items: 19,122 orders (**38.24%**)
   - 3 distinct line items: 11,095 orders (**22.19%**)
   - 4 distinct line items: 4,992 orders (**9.98%**)
   - 5 distinct line items: 2,416 orders (**4.83%**)
   - **Mean Basket Size:** **2.3190** line items per order
   - **Median Basket Size:** **2.0** items (Min: 1, Max: 5, Zero-item orders: 0)
   - **Total Line Items:** **115,952** across 50,000 orders

2. **Line-Item Quantity (Portion Units per Line Item):**
   - 1 unit: 83,312 line items (**71.85%**)
   - 2 units: 23,358 line items (**20.14%**)
   - 3 units: 6,901 line items (**5.95%**)
   - 4 units: 2,381 line items (**2.05%**)
   - **Mean Quantity per Line Item:** **1.3820** units

---

## 2. Chronological Precedence & Funnel Progression Rules

### 2.1 Timestamp Boundaries
- **Timezone Convention:** Indian Standard Time (IST / UTC+05:30 context, stored as ISO 8601 strings `YYYY-MM-DD HH:MM:SS`).
- **Operational Window:** January 1, 2025 00:00:00 to December 31, 2025 23:59:59.
- **Year-End Registration Rule:** User registrations are capped at December 31, 2025 18:00:00. Any subsequent sessions or transactions for year-end cohorts must occur strictly between their signup time and December 31, 2025 23:59:59. Zero events or sessions exist outside 2025.

### 2.2 Chronological Invariant Chain
For every customer interaction:
$$t_{\text{user\_signup}} \le t_{\text{session\_start}} \le t_{\text{event\_1}} \le t_{\text{event\_2}} \le \dots \le t_{\text{event\_n}} \le t_{\text{session\_end}} \le 2025\text{-}12\text{-}31\text{ }23:59:59$$
And for orders:
$$t_{\text{session\_start}} \le t_{\text{order\_timestamp}} \le t_{\text{session\_end}}$$
$$t_{\text{order\_timestamp}} < t_{\text{delivery\_timestamp}} \quad (\text{for delivered / refunded orders})$$

### 2.3 Funnel Progression & Conversion Taxonomy
1. **Ordering Session Funnel (50,000 sessions):**
   Traverses complete intent stages:
   $$\text{app\_open} \longrightarrow \text{search\_restaurant} \longrightarrow \text{view\_restaurant} \longrightarrow \text{view\_menu\_item} \longrightarrow \text{add\_to\_cart} \longrightarrow [\text{apply\_coupon}] \longrightarrow \text{initiate\_checkout} \longrightarrow \text{order\_confirmed}$$
   - The `order_confirmed` event timestamp matches `orders.order_timestamp` exactly.
   - All items added to cart belong strictly to the fulfilling restaurant partner.
2. **Abandoned Checkout / Cart Sessions (~25,000 sessions):**
   User browses, adds items to cart, and either drops off at Cart or abandons during `initiate_checkout` without `order_confirmed`.
3. **Browse / Search Only Sessions (~75,000 sessions):**
   User inspects multiple restaurant menus and dishes across different cuisines without adding to cart.
4. **Bounce Sessions (~30,000 sessions):**
   Single interaction (`app_open`) with session duration $< 30$ seconds.

---

## 3. Data Cleaning, Transformation & Quarantine Rules (ETL Layer)

The ETL pipeline enforces strict quality gates during transformation:

### 3.1 Quarantine Gate Criteria
A record is rejected from processed analytics and moved to `data/processed/quarantine/{table}_quarantine.csv` if:
1. **Missing / Duplicate Primary Key:** Primary key is null, blank, or has occurred previously in the ingestion run.
2. **Orphaned Foreign Key:** Any relational identifier (`user_id`, `restaurant_id`, `session_id`, `item_id`) does not resolve to an active record in parent dimensions.
3. **Chronological Inversion:**
   - Session starts before user account creation.
   - Session conclusion occurs prior to session start.
   - Event timestamp falls outside containing session duration.
   - Order placement occurs outside session duration.
   - Delivery timestamp precedes order submission for delivered orders.
4. **Financial Discrepancy:**
   - $\text{total\_amount} \ne \text{subtotal\_amount} + \text{delivery\_fee} - \text{discount\_amount} + \text{tip\_amount}$.
   - Line items sum $\ne$ order subtotal.
   - Non-positive prices or totals.
5. **Categorical Domain Violation:**
   - Values outside approved sets for city, device, status, payment method, event type, or screen name.
6. **Cross-Restaurant Order Mismatch:**
   - Line item catalog entry does not belong to the order's fulfilling restaurant partner.

*ETL Invariant: Invalid records are never silently modified or repaired. They are quarantined with explicit failure reasons, and all raw source files remain 100% immutable.*

---

## 4. Product KPI Metric Definitions

### 4.1 Funnel Conversion KPIs
- **Overall Session-to-Order Conversion Rate:**
  $$\text{Conversion Rate} = \frac{\text{Count of Sessions with } \text{order\_confirmed}}{\text{Total Sessions}} \times 100\% \quad (\approx 27.8\%)$$
- **Cart-to-Checkout Conversion Rate:**
  $$\text{Cart-to-Checkout Rate} = \frac{\text{Sessions with } \text{initiate\_checkout}}{\text{Sessions with } \text{add\_to\_cart}} \times 100\%$$
- **Checkout Drop-Off Rate:**
  $$\text{Checkout Abandonment} = \frac{\text{Sessions with } \text{initiate\_checkout} - \text{Sessions with } \text{order\_confirmed}}{\text{Sessions with } \text{initiate\_checkout}} \times 100\%$$

### 4.2 Unit Economics & Monetary KPIs
- **Average Order Value (AOV):**
  $$\text{AOV} = \frac{\sum_{\text{delivered}} \text{subtotal\_amount}}{\text{Count of Delivered Orders}} = \frac{₹30,522,897.00}{45,516} \approx ₹670.60$$
- **Gross Merchandise Value (GMV):** Cumulative delivered subtotal amount ($₹30,522,897.00$).
- **Gross Inbound Placed Revenue:** Cumulative placed subtotal amount ($₹33,527,479.00$).
- **Coupon Penetration Rate:** Percentage of orders utilizing a discount promotion (~45%).

### 4.3 Cohort Retention & Churn Dynamics
- **Cohort Grouping:** Users grouped by `signup_cohort_month` (2025-01 through 2025-12).
- **$N$-Month Retention Rate:**
  $$\text{Retention Rate}_{M_0 \rightarrow M_N} = \frac{\text{Distinct users ordering in Month } M_N}{\text{Total users acquired in Cohort } M_0} \times 100\%$$
- **Customer Status Taxonomy:**
  - `Active`: Placed an order within the last 30 days of the calendar window.
  - `At-Risk`: Last order placed between 31 and 60 days ago.
  - `Dormant / Churned`: No order placed for $> 60$ days.
  - `Prospect / Non-Ordering`: Acquired user with 0 completed orders.
