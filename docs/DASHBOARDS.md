# BitePulse — Power BI Dashboard Showcase & Visual Specification

The BitePulse Power BI report (`powerbi/BitePulse_Analytics.pbip`) contains **six completed analytical pages** built over a 13-relationship star-schema semantic model backed by PostgreSQL (`bitepulse_db`).

---

## Page 1: Executive Overview

![Executive Overview](dashboard_screenshots/page-1-executive-overview.jpg)

- **Business Objective:** Provide leadership with a single-pane health check of gross demand, fulfilled revenue, order completion reliability, and exception drivers across 2025.
- **Key Questions Answered:**
  - What is our overall order volume, realized GMV, and fulfillment efficiency?
  - How are orders and delivered GMV trending month-over-month throughout 2025?
  - Which merchant partners drive the most revenue, and what shares of orders fail via user cancellation, restaurant rejection, or refund?
- **KPIs Displayed:**
  - `Placed Orders` (**50,000**), `Delivered Orders` (**45,516**), `Delivered Revenue (GMV)` (**₹30.52M** / ₹30,522,897), `Average Order Value (AOV)` (**₹670.60**), `Fulfillment Rate %` (**91.03%**)
  - Exception KPI cards: `User Cancelled Orders` (**2,221** / **4.44%**), `Restaurant Cancelled Orders` (**1,277** / **2.55%**), `Refunded Orders` (**986** / **1.97%**)
- **Visualizations & Measures:**
  - **Line & Clustered Column Chart (`Monthly Delivered Revenue & Orders`):** `dim_date[YearMonth]` vs `[Delivered Revenue (GMV)]` & `[Placed Orders]` with `[Delivered GMV MoM Growth %]` and `[Effective Take Rate %]` tooltips.
  - **Donut Chart (`Order Status Distribution`):** `fct_orders[order_status]` by `[Placed Orders]`.
  - **Table (`Top Restaurants by Delivered Revenue`):** `[Restaurant Rank by GMV]`, `dim_restaurants[restaurant_name]`, `[Delivered Revenue (GMV)]`, `[Delivered Orders]`, `[Average Order Value (AOV)]`, `[Fulfillment Rate %]`.
- **Dimensions & Filters:** `dim_date[Date]` date-range slicer, `dim_restaurants[city]` dropdown slicer.
- **Key Business Insights:** Order volume and GMV compound strongly into Q4 (`2025-12` peaks above ₹6M GMV), while maintaining a consistent 91.03% fulfillment baseline; user-initiated cancellations (4.44%) outpace kitchen rejections (2.55%) nearly 2:1.

---

## Page 2: Sales & Profitability

![Sales & Profitability](dashboard_screenshots/page-2-sales-profitability.jpg)

- **Business Objective:** Diagnose platform monetization, culinary revenue mix, price-tier economics, and weekly demand seasonality.
- **Key Questions Answered:**
  - What share of delivered food GMV does BitePulse retain as platform commission?
  - Which cuisines and pricing tiers (`$`, `$$`, `$$$`) generate the highest realized GMV?
  - How does delivered GMV distribute across calendar months and days of the week?
- **KPIs Displayed:** `Delivered Revenue (GMV)` (**₹30.52M**), `Placed Orders` (**50,000**), `Effective Take Rate %` (**19.91%**), `Average Order Value (AOV)` (**₹670.60**), `Delivered Orders` (**45,516**).
- **Visualizations & Measures:**
  - **Column Chart (`Monthly Delivered Revenue`):** `dim_date[YearMonth]` by `[Delivered Revenue (GMV)]`.
  - **Column Chart (`Delivered GMV by Cuisine`):** `dim_restaurants[cuisine_type]` by `[Delivered Revenue (GMV)]`.
  - **Matrix (`Cuisine × Pricing Tier Performance`):** `dim_restaurants[cuisine_type]` $\times$ `dim_restaurants[pricing_tier]` showing conditional-formatted `[Delivered Revenue (GMV)]` (Total `₹3,05,22,897.00`).
  - **Column Chart (`Delivered GMV by Day of Week`):** `dim_date[DayOfWeekName]` by `[Delivered Revenue (GMV)]`.
- **Dimensions & Filters:** `dim_date[Date]` date-range slicer, `dim_restaurants[city]` dropdown slicer.
- **Key Business Insights:** Mid-range (`$$`) partners drive ₹16.04M (52.55% of total GMV), led by *Pizza & Italian* (₹4.20M) and *Biryani* (₹4.17M), whereas day-of-week demand remains broadly balanced around ₹4M+ per weekday across 2025.

---

## Page 3: Customer Intelligence & Lifecycle

![Customer Intelligence & Lifecycle](dashboard_screenshots/page-3-customer-intelligence.jpg)

- **Business Objective:** Evaluate user acquisition channel mix, platform/geography footprints, onboarding activation, cohort retention trajectories, and RFM lifecycle distribution.
- **Key Questions Answered:**
  - What share of registered users convert into ordering and repeat buyers?
  - Which acquisition channels, device families, and cities drive the largest user base?
  - How does long-term cohort retention evolve across signup cohorts (`2025-01` to `2025-12`)?
- **KPIs Displayed:** `Registered Customers` (**15,000**), `Ordering Customers` (**12,494**), `Customer Activation Rate %` (**83.29%**), `Repeat Customers` (**8,608**), `Average Order Value (AOV)` (**₹670.60**).
- **Visualizations & Measures:**
  - **Bar / Column Charts (`Customers by Acquisition Channel`, `Customers by Device Family`, `Customer Distribution by City`):** Distinct `dim_users[user_id]` counts by channel, device, and metro.
  - **Cohort Matrix (`Customer Cohort Retention`):** `agg_customer_retention[cohort_month]` $\times$ `agg_customer_retention[cohort_age_label]` (`Month 0`–`Month 11`) showing `[Retention Rate]`.
  - **Bar Chart (`Customer Count by RFM Segment`):** `agg_customer_rfm[rfm_segment]` by `[RFM Customer Count]`.
- **Dimensions & Filters:** `dim_date[Date]` slicer, `dim_restaurants[city]` slicer.
- **Key Business Insights:** Organic (4.4K), Google Search (3.8K), and Instagram Ads (3.1K) supply 75% of registrations; Android holds ~68% of users; cohorts stabilize around 30%–37% mid-year retention while `Loyal Customers` (2,702) and `Champions` (2,343) form the core high-value RFM segments.

---

## Page 4: Restaurant & Menu Performance

![Restaurant & Menu Performance](dashboard_screenshots/page-4-restaurant-menu-performance.jpg)

- **Business Objective:** Surface partner-level commercial rankings, dish revenue leaders, and merchant fulfillment reliability without relationship ambiguity.
- **Key Questions Answered:**
  - Which individual restaurants and dishes generate the highest delivered revenue?
  - How do fulfillment rates behave across low-volume versus high-volume restaurant partners?
  - Which cuisines account for the largest revenue share?
- **KPIs Displayed:** `Total Restaurants` (**350**), `Delivered Revenue (GMV)` (**₹30.52M**), `Delivered Orders` (**45,516** / `46K` rounded card), `Average Order Value (AOV)` (**₹670.60**).
- **Visualizations & Measures:**
  - **Table (`Restaurant Leaderboard`):** `dim_restaurants[restaurant_name]` with `[Delivered Revenue (GMV)]`, `[Delivered Orders]`, `[Average Order Value (AOV)]`, `[Fulfillment Rate %]`.
  - **Bar Chart (`Cuisine performance`):** `dim_restaurants[cuisine_type]` by `[Delivered Revenue (GMV)]`.
  - **Bar Chart (`Menu item performance`):** `dim_menu_items[item_name]` by `[Delivered Item Revenue]` (line-item anti-fan-out measure matching GMV).
  - **Scatter Plot (`Restaurant fulfillment performance`):** `[Delivered Orders]` (X) vs `[Fulfillment Rate %]` (Y) per `dim_restaurants[restaurant_name]`.
- **Dimensions & Filters:** `dim_restaurants`, `dim_menu_items` (`TREATAS`-safe cross-filtering from restaurants without direct active cycle).
- **Key Business Insights:** High-volume partners (>200 delivered orders) cluster consistently around 88%–94% fulfillment reliability, while top menu items (*Special Mutton Biryani* at ₹0.60M, *Pepperoni Pizza (10 inch)* at ₹0.56M) anchor dish-level GMV.

---

## Page 5: Funnel & Delivery Operations

![Funnel & Delivery Operations](dashboard_screenshots/page-5-funnel-delivery-operations.jpg)

- **Business Objective:** Pinpoint clickstream conversion drop-offs across browsing stages and audit courier transit speed, SLA compliance, and cancellation accountability.
- **Key Questions Answered:**
  - How many distinct sessions progress sequentially from App Open to Order Confirmed?
  - What percentage of delivered orders meet the 45-minute delivery SLA?
  - Are cancellations driven primarily by customers or merchant kitchens, and does transit speed vary across cities?
- **KPIs Displayed:** `Total Sessions` (**1,80,000**), `Session Conversion Rate %` (**27.78%**), `Fulfillment Rate %` (**91.03%**), `Avg Delivery Time (mins)` (**41.5** / 41.46 mins).
- **Visualizations & Measures:**
  - **Funnel Chart (`Customer Conversion Funnel`):** 7 sequential stages from `agg_conversion_funnel[stage_name]` by `distinct_sessions` (`180K` $\to$ `132K` $\to$ `86K` $\to$ `55K` $\to$ `50K` $\to$ `50K` $\to$ `50K`; 27.8% end-to-end).
  - **Gauge (`Orders Delivered Within 45 Minutes`):** `Cancellation Categories[Delivery SLA Rate %]` (**58.34%** on delivered orders).
  - **Bar Charts (`Delivery Time Distribution`, `Order Cancellation by Responsible Party`, `Average Delivery Time by City`):** Buckets (`16–30`, `31–45`, `46–60`, `Above 60 min`), User (`2.2K`) vs Restaurant (`1.3K`) cancellations, and city-level average transit times (`41.22` to `41.57` mins).
  - **Donut Chart (`Order Status Distribution`):** `fct_orders[order_status]` by `[Placed Orders]`.
- **Dimensions & Filters:** `agg_conversion_funnel`, `fct_orders[Delivery Time Bucket]`, `Cancellation Categories`, `dim_users[city]`.
- **Key Business Insights:** Most session attrition occurs pre-cart (`App Open` 180K $\to$ `Menu View` 55K), whereas `Add to Cart` $\to$ `Order Confirmed` retains >99% sequentially; courier transit times are uniform across cities (~41.5 mins), leaving 41.66% of delivered orders above the 45-minute SLA.

---

## Page 6: Retention & Experimentation

![Retention & Experimentation](dashboard_screenshots/page-6-retention-experimentation.jpg)

- **Business Objective:** Evaluate long-term repeat customer momentum, RFM portfolio composition, cohort durability, and statistically validated A/B product experiment outcomes.
- **Key Questions Answered:**
  - How is monthly repeat purchasing evolving across 2025?
  - Which RFM segments dominate the active customer base?
  - Did either product experiment (`EXP_CHECKOUT_ONE_CLICK` or `EXP_DYNAMIC_DELIVERY_FEE`) meaningfully change post-exposure conversion?
- **KPIs Displayed:** `Repeat Customers` (**8,608**), `Repeat Customer Rate %` (**68.90%**), `Active RFM Customers` (**12,126**), `Total Experiments` (**2**).
- **Visualizations & Measures:**
  - **Cohort Matrix (`Customer Cohort Retention`):** `agg_customer_retention[cohort_month]` $\times$ `cohort_age_months` showing `[Retention Rate]`.
  - **Line Chart (`Monthly Repeat Purchase Trend`):** `dim_date[YearMonth]` vs `_Measures[Monthly Repeat Customers]` (prior-history delivered repeat buyers growing from `25` in `2025-01` to `4,750` in `2025-12`).
  - **Clustered Column Chart (`Control vs Treatment Conversion Rate`):** `agg_experiment_results[experiment_id]` & `variant` vs `Average of conversion_rate` (`EXP_DYNAMIC_DELIVERY_FEE`: **78.19%** control vs **77.77%** treatment; `EXP_CHECKOUT_ONE_CLICK`: **76.90%** control vs **77.71%** treatment).
  - **Donut Chart (`Customer Distribution by RFM Segment`):** Share of customers across RFM segments (`Loyal Customers` 22.28%, `Champions` 19.32%, `Lost Customers` 12.78%, etc., excluding unclassified).
- **Dimensions & Filters:** `dim_date[YearMonth]`, `agg_customer_retention`, `agg_customer_rfm`, `agg_experiment_results`.
- **Key Business Insights:** Repeat purchasing accelerates steadily month over month (`25` $\to$ `4,750`), anchored by Champions and Loyalists; neither A/B test achieved statistical significance ($p = 0.4934$ and $p = 0.7237$), preventing false rollout decisions.
