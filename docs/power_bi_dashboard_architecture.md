# BitePulse — Power BI Dashboard Architecture & UI Specification

This document provides the complete layout, visual hierarchy, field mappings, slicer interactions, and UX specifications for the **6-Page BitePulse Executive & Product Intelligence Report** (`powerbi/BitePulse_Analytics.pbip`).

---

## 1. Global Report Standards & Design System

### 1.1 Canvas & Responsive Specifications
- **Standard Canvas Size:** 16:9 Widescreen (1920 × 1080 px resolution; scalable to 1280 × 720).
- **Grid Layout:** 12-column responsive fluid grid with 16px gutter spacing.
- **Top Navigation Banner:** 64px persistent header across all pages featuring:
  - Corporate Logo & Title: `BitePulse Analytics Platform`
  - Active Data Refresh Indicator (`PostgreSQL Warehouse Ground Truth — 2025 Full Year`)
  - Global Page Navigation Tabs (1 to 6)
  - Global Filter Reset button
- **Left Slicer Drawer / Bar:** 240px collapsable side panel containing synchronized slicers:
  - `dim_date[Date]` (Relative Date Range / Slider)
  - `dim_restaurants[city]` (Multi-select dropdown: Bangalore, Mumbai, Delhi-NCR, Hyderabad)
  - `dim_users[signup_channel]` (Organic, Paid Search, Social, Referral)
  - `fct_sessions[device_type]` (iOS, Android, Web)

### 1.2 Color Palette & Semantic Tokens
- **Primary Brand Color:** Deep Indigo (`#1E1B4B`)
- **Accent & Primary Action:** Energetic Saffron / Coral (`#FF5722`)
- **Neutral Dark (Text/Headers):** Slate 900 (`#0F172A`)
- **Neutral Light (Card Backgrounds):** Clean White (`#FFFFFF`) / Light Slate (`#F8FAFC`)
- **Success / Positive Growth:** Emerald Green (`#10B981`)
- **Warning / Moderate Friction:** Amber Gold (`#F59E0B`)
- **Alert / Defect / Drop-off:** Crimson Rose (`#EF4444`)

---

## 2. Page 1: Executive Overview

### 2.1 Persona & Purpose
- **Target Persona:** Chief Executive Officer (CEO), Chief Operating Officer (COO), VP of Product.
- **Core Questions Answered:**
  - What is our overall business volume and merchandise run-rate (Delivered GMV)?
  - How healthy is our fulfillment network and what is our platform defect rate?
  - Are we growing sustainably month-over-month in both GMV and active orders?

### 2.2 Visual Inventory & Grid Layout
1. **Top KPI Strip (Y: 80px, Height: 120px):**
   - **Card 1:** `[Delivered Revenue (GMV)]` — Formatted as `₹30.52M` with callout subtext `Delivered GMV YTD: ₹30.52M`.
   - **Card 2:** `[Placed Orders]` — Formatted as `50,000` with secondary label `Delivered: 45,523`.
   - **Card 3:** `[Average Order Value (AOV)]` — Formatted as `₹670.50` (`+3.2% vs target`).
   - **Card 4:** `[Fulfillment Rate %]` — Formatted as `91.05%` (Target: `90.00%`).
   - **Card 5:** `[Platform Commission]` — Formatted as `₹6.08M` (Effective Take Rate: `19.91%`).

2. **Trend Chart — Left Panel (X: 20px, Y: 220px, Width: 1100px, Height: 440px):**
   - **Visual Type:** Line and Clustered Column Chart (Dual-Axis).
   - **Shared X-Axis:** `dim_date[YearMonth]` (sorted by `dim_date[YearMonthSort]`).
   - **Column Values (Left Y-Axis):** `[Delivered Revenue (GMV)]` (Bar fill: `#1E1B4B`).
   - **Line Values (Right Y-Axis):** `[Delivered GMV MoM Growth %]` (Line color: `#FF5722`, Stroke: 3px, Markers enabled).
   - **Tooltip:** `[Placed Orders]`, `[Delivered Orders]`, `[Effective Take Rate %]`.

3. **Defect Breakdown — Right Panel (X: 1140px, Y: 220px, Width: 740px, Height: 440px):**
   - **Visual Type:** Donut Chart / Horizontal Stacked Bar.
   - **Legend / Axis:** Order Terminal Defect Category (`User Cancelled`, `Restaurant Cancelled`, `Refunded`, `Delivered`).
   - **Values:** `[Placed Orders]`.
   - **Data Colors:** Delivered (`#10B981`), User Cancelled (`#F59E0B`), Restaurant Cancelled (`#EF4444`), Refunded (`#8B5CF6`).

4. **City Performance Matrix — Bottom Panel (X: 20px, Y: 680px, Width: 1860px, Height: 360px):**
   - **Visual Type:** Matrix / Table.
   - **Rows:** `dim_restaurants[city]`.
   - **Values:** `[Placed Orders]`, `[Delivered Orders]`, `[Delivered Revenue (GMV)]`, `[Average Order Value (AOV)]`, `[Fulfillment Rate %]`, `[Platform Commission]`, `[Effective Take Rate %]`.
   - **Conditional Formatting:**
     - Data Bars on `[Delivered Revenue (GMV)]` (Deep Indigo).
     - Font color on `[Fulfillment Rate %]` (Green if >= 90%, Red if < 88%).

---

## 3. Page 2: Sales & Profitability

### 3.1 Persona & Purpose
- **Target Persona:** Chief Financial Officer (CFO), Head of Monetization, Commercial Directors.
- **Core Questions Answered:**
  - What are the primary revenue drivers and unit economics per order?
  - How much margin is diluted through customer discounts versus earned via delivery surcharges?
  - What is the revenue breakdown across payment methods and customer spend tiers?

### 3.2 Visual Inventory & Grid Layout
1. **Top Waterfall / Margin Breakdown (X: 20px, Y: 80px, Width: 1200px, Height: 460px):**
   - **Visual Type:** Waterfall Chart.
   - **Category:** Transaction Balance Sheet Component.
     - Starting Pillar: `[Placed Gross Subtotal]` (`₹33.53M`)
     - Subtract: `[Defect Subtotal Lost]` (`-₹3.00M`)
     - Baseline: `[Delivered Revenue (GMV)]` (`₹30.52M`)
     - Add: `[Delivery Fees]` (`+₹1.75M`)
     - Add: `[Courier Tips]` (`+₹0.80M`)
     - Subtract: `[Discounts Deducted]` (`-₹2.25M`)
     - Final Total Pillar: `[Customer Billed Total]` (`₹33.83M`)
   - **Value:** Currency Amounts.
   - **Colors:** Additions (`#10B981`), Reductions (`#EF4444`), Total (`#1E1B4B`).

2. **Take Rate & Commission Distribution (X: 1240px, Y: 80px, Width: 640px, Height: 460px):**
   - **Visual Type:** Gauge & Clustered Bar Chart.
   - **Gauge:** `[Effective Take Rate %]` (Target: 20.00%, Current: 19.91%, Range: 0% to 30%).
   - **Bar Breakdown:** Commission by `dim_restaurants[cuisine_type]`.

3. **Payment Method Analysis (X: 20px, Y: 560px, Width: 900px, Height: 480px):**
   - **Visual Type:** 100% Stacked Bar Chart.
   - **Y-Axis:** `dim_date[YearMonth]`.
   - **X-Axis:** `[Customer Billed Total]`.
   - **Legend:** `fct_orders[payment_method]` (UPI, Credit Card, Debit Card, Net Banking, Cash on Delivery).
   - **Callout Insight:** UPI accounts for 58% of volume with lowest checkout abandonment.

4. **Spend Tier Histogram & Contribution (X: 940px, Y: 560px, Width: 940px, Height: 480px):**
   - **Visual Type:** Column Chart with Pareto Line.
   - **X-Axis:** Calculated Order Value Buckets (`< ₹300`, `₹300 - ₹500`, `₹500 - ₹1000`, `₹1000 - ₹2000`, `> ₹2000`).
   - **Left Y-Axis (Columns):** `[Delivered Orders]`.
   - **Right Y-Axis (Line):** Cumulative GMV % Contribution.

---

## 4. Page 3: Customer Intelligence & Lifecycle

### 4.1 Persona & Purpose
- **Target Persona:** VP of Growth, CRM Lead, Customer Lifecycle Marketing Manager.
- **Core Questions Answered:**
  - What proportion of registered accounts activate into paying customers?
  - How many customers become repeat buyers and what is their order frequency distribution?
  - What is the cumulative lifetime value (LTV) across customer acquisition channels?

### 4.2 Visual Inventory & Grid Layout
1. **Customer Activation Funnel Card Strip (X: 20px, Y: 80px, Width: 1860px, Height: 140px):**
   - **Card 1:** `[Registered Customers]` — `20,000`
   - **Card 2:** `[Ordering Customers]` — `18,348`
   - **Card 3:** `[Customer Activation Rate %]` — `91.74%`
   - **Card 4:** `[Single-Order Customers]` — `5,099` (27.79% of transactors)
   - **Card 5:** `[Repeat Customers]` — `13,249` (72.21% of transactors)
   - **Card 6:** `[Delivered Revenue per Ordering Customer]` — `₹1,663.56`

2. **Order Frequency Distribution (X: 20px, Y: 240px, Width: 900px, Height: 440px):**
   - **Visual Type:** Column Chart.
   - **X-Axis:** Lifetime Orders Bucket (`1 order`, `2 orders`, `3-5 orders`, `6-10 orders`, `> 10 orders`).
   - **Y-Axis:** Distinct User Count (`DISTINCTCOUNT(dim_users[user_id])`).
   - **Data Label:** User count and % of active user base.

3. **Acquisition Channel Performance (X: 940px, Y: 240px, Width: 940px, Height: 440px):**
   - **Visual Type:** Scatter Plot / Bubble Chart.
   - **X-Axis:** `[Customer Activation Rate %]`.
   - **Y-Axis:** `[Delivered Revenue per Ordering Customer]`.
   - **Bubble Size:** `[Ordering Customers]`.
   - **Legend:** `dim_users[signup_channel]` (Organic, Referral, Paid Search, Social).

4. **Monthly Signup Cohort Retention Matrix (X: 20px, Y: 700px, Width: 1860px, Height: 340px):**
   - **Visual Type:** Matrix with Heatmap Gradient.
   - **Rows:** `dim_users[signup_date]` (Grouped by Month: `2025-01`, `2025-02`, etc.).
   - **Columns:** Order Month (`Month 0`, `Month 1`, `Month 2`, ..., `Month 11`).
   - **Values:** Cohort Order Retention % (`Orders in Month N / Signup Cohort Size`).
   - **Conditional Formatting:** 3-color gradient (0% = `#FFFFFF`, 25% = `#93C5FD`, 50%+ = `#1D4ED8`).

---

## 5. Page 4: Restaurant & Menu Intelligence

### 5.1 Persona & Purpose
- **Target Persona:** Head of Merchant Partnerships, Culinary Category Managers.
- **Core Questions Answered:**
  - Who are our top merchant partners driving platform volume and commission?
  - Which culinary categories dominate order frequency versus average basket size?
  - Which individual menu items are high-volume margin leaders?

### 5.2 Visual Inventory & Grid Layout
1. **Merchant Leaderboard (X: 20px, Y: 80px, Width: 1100px, Height: 580px):**
   - **Visual Type:** Matrix with Horizontal Bar Inset.
   - **Rows:** `dim_restaurants[city]` > `dim_restaurants[restaurant_name]`.
   - **Values:**
     - `[Delivered Orders]`
     - `[Delivered Revenue (GMV)]`
     - `[Platform Commission]`
     - `[Effective Take Rate %]`
     - `[Restaurant Commission Contribution %]`
     - `[Restaurant Rank by GMV]`
   - **Drill-down:** City -> Restaurant -> Category -> Menu Item.

2. **Cuisine Category Treemap (X: 1140px, Y: 80px, Width: 740px, Height: 580px):**
   - **Visual Type:** Treemap.
   - **Group:** `dim_restaurants[cuisine_type]` (North Indian, South Indian, Biryani, Fast Food, Chinese, Desserts).
   - **Values:** `[Delivered Revenue (GMV)]`.
   - **Tooltip:** `[Units Delivered]`, `[Delivered Item Revenue]`, `[Active Restaurants]`.

3. **Top 20 Menu Items by Delivered Revenue (X: 20px, Y: 680px, Width: 1200px, Height: 360px):**
   - **Visual Type:** Horizontal Clustered Bar Chart.
   - **Y-Axis:** `dim_menu_items[item_name]` (Top 20 filter applied).
   - **X-Axis:** `[Delivered Item Revenue]`.
   - **Legend / Color:** `dim_menu_items[is_veg]` (Green for Vegetarian, Red/Orange for Non-Vegetarian).

4. **Dish Pricing vs Order Volume Scatter (X: 1240px, Y: 680px, Width: 640px, Height: 360px):**
   - **Visual Type:** Scatter Chart.
   - **X-Axis:** `dim_menu_items[price]` (Dish Price in ₹).
   - **Y-Axis:** `[Units Ordered]`.
   - **Details:** `dim_menu_items[item_name]`.
   - **Play Axis:** None (Static full year distribution).

---

## 6. Page 5: Funnel & Delivery Operations

### 6.1 Persona & Purpose
- **Target Persona:** VP of Product, Logistics / Fleet Operations Director.
- **Core Questions Answered:**
  - Where do customers drop off in the 6-stage browsing-to-purchase funnel?
  - How does session conversion differ across mobile platforms (iOS vs Android vs Web)?
  - Are couriers meeting the 45-minute delivery SLA, and where do delivery bottlenecks emerge?

### 6.2 Visual Inventory & Grid Layout
1. **6-Stage Session Conversion Funnel (X: 20px, Y: 80px, Width: 1100px, Height: 480px):**
   - **Visual Type:** Horizontal Funnel Chart / Stepped Process Bar.
   - **Stages:**
     1. App Open: `180,000` (100.0%)
     2. View Restaurant: `154,021` (85.57%)
     3. View Menu Item: `112,654` (62.59%)
     4. Add to Cart: `75,198` (41.78%)
     5. Initiate Checkout: `56,412` (31.34%)
     6. Order Confirmed: `50,000` (27.78%)
   - **Data Labels:** Absolute Session Count & Stage Drop-off % (`[Cart to Checkout Conversion %]`: `75.02%`, `[Checkout to Order Conversion %]`: `88.63%`, `[Checkout Abandonment Rate %]`: `11.37%`).

2. **Conversion & Bounce Rate by Device (X: 1140px, Y: 80px, Width: 740px, Height: 480px):**
   - **Visual Type:** Clustered Column Chart.
   - **X-Axis:** `fct_sessions[device_type]` (iOS, Android, Web).
   - **Y-Axis 1:** `[Session Conversion Rate %]`.
   - **Y-Axis 2:** `[Bounce Rate %]`.
   - **Callout Card:** Overall Bounce Rate `14.43%`, Avg Session Duration `496.2 sec`.

3. **Delivery Time Distribution & SLA Thresholds (X: 20px, Y: 580px, Width: 1100px, Height: 460px):**
   - **Visual Type:** Histogram / Column Chart with Reference Bands.
   - **X-Axis:** Delivery Time Buckets (`< 20m`, `20-30m`, `30-40m`, `40-45m`, `45-60m`, `> 60m`).
   - **Y-Axis:** Count of Delivered Orders.
   - **Constant Line 1 (Green):** 45-minute SLA Marker (`78.64% fulfilled within SLA`).
   - **Constant Line 2 (Red):** 60-minute Extreme Delay Marker (`3.42% severe delays`).

4. **Operational Delivery Metrics by City (X: 1140px, Y: 580px, Width: 740px, Height: 460px):**
   - **Visual Type:** Radar Chart / Clustered Bar Chart.
   - **Y-Axis:** `dim_restaurants[city]`.
   - **Values:**
     - `[Avg Delivery Time (mins)]` (Overall: `38.2 mins`)
     - `[Median Delivery Time (mins)]` (Overall: `37.0 mins`)
     - `[SLA Delivery Under 45m %]`
     - `[Extreme Delivery Delay Over 60m %]`
   - **Conditional Formatting:** Red alert if `[Extreme Delivery Delay Over 60m %]` > 5.0%.

---

## 7. Page 6: Retention & Experimentation (A/B Testing)

### 7.1 Persona & Purpose
- **Target Persona:** Head of Experimentation, Data Science Lead, Product Growth Managers.
- **Core Questions Answered:**
  - What are the conversion uplifts observed in active product experiments?
  - Are treatment variations statistically significant ($p < 0.05$)?
  - How do retention curves evolve over 30-day, 60-day, and 90-day post-signup windows?

### 7.2 Visual Inventory & Grid Layout
1. **Active Experiment Selector & Summary (X: 20px, Y: 80px, Width: 1860px, Height: 160px):**
   - **Slicer:** Single-select dropdown on `fct_experiment_assignments[experiment_name]`:
     - `EXP_SEARCH_RANKING_V2`
     - `EXP_DYNAMIC_DELIVERY_FEE`
   - **Card 1:** `[Assigned Users]`
   - **Card 2:** `[Control Conversion Rate %]`
   - **Card 3:** `[Treatment Conversion Rate %]`
   - **Card 4:** `[Absolute Conversion Difference %]`
   - **Card 5:** `[Relative Uplift %]`

2. **Variant Performance Comparison (X: 20px, Y: 260px, Width: 900px, Height: 440px):**
   - **Visual Type:** Clustered Bar Chart with Error Bars.
   - **Y-Axis:** `fct_experiment_assignments[variant]` (Control vs Treatment).
   - **X-Axis:** `[Experiment Conversion Rate %]`.
   - **Callout Insight Box:**
     - For `EXP_SEARCH_RANKING_V2`: Treatment Conversion `78.02%` vs Control `77.93%` ($\Delta = +0.09\%$, $p = 0.941$, Not Significant).
     - For `EXP_DYNAMIC_DELIVERY_FEE`: Treatment Conversion `77.77%` vs Control `78.19%` ($\Delta = -0.42\%$, $p = 0.724$, Not Significant).

3. **Cumulative Retention Curves by Acquisition Cohort (X: 940px, Y: 260px, Width: 940px, Height: 440px):**
   - **Visual Type:** Multi-Line Chart.
   - **X-Axis:** Days Since Registration (`Day 0` to `Day 90`).
   - **Y-Axis:** % of Cohort Placing Repeat Order.
   - **Legend:** Acquisition Quarter (`2025-Q1`, `2025-Q2`, `2025-Q3`, `2025-Q4`).

4. **Experiment Diagnostics & Integrity Check (X: 20px, Y: 720px, Width: 1860px, Height: 320px):**
   - **Visual Type:** Matrix.
   - **Rows:** `experiment_name` > `variant`.
   - **Columns / Metrics:**
     - Sample Ratio Mismatch (SRM) Check: Assigned User Ratio (`49.95% : 50.05%` — Balanced).
     - `[Converted Experiment Users]`
     - `[Delivered Revenue (GMV)]`
     - `[Average Order Value (AOV)]`
     - `[Bounce Rate %]`

---

## 8. Interactivity, Drill-Throughs & Tooltip Pages

### 8.1 Tooltip Pages
- **`TT_RestaurantSummary` (320 × 240 px):**
  - Activated when hovering over any restaurant name.
  - Visuals: Mini card with `AOV`, `Fulfillment Rate %`, `Avg Delivery Time`, and top 3 dishes.
- **`TT_CustomerSegment` (320 × 240 px):**
  - Activated when hovering over acquisition channels or customer lifetime buckets.
  - Visuals: Spend distribution and preferred payment method.

### 8.2 Drill-Through Pathways
1. **City Drill-Through:**
   - Source: City rows in Executive Overview / Operations.
   - Target: Dedicated filtered view showing local merchant saturation, SLA performance, and top cuisines.
2. **Restaurant Detail Drill-Through:**
   - Source: Restaurant names in Page 4 (Restaurant Leaderboard).
   - Target: Granular menu performance page showing dish-level unit economics, hourly order distribution, and defect rates.
