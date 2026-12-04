# BitePulse — Verified 2025 Analytics Findings

All metrics below are computed directly from the PostgreSQL warehouse (`bitepulse_db`, `analytics` schema) and reconciled with Power BI Desktop semantic models and SQL test assertions for **January 1 – December 31, 2025**.

---

## 1. Executive Unit Economics & Order Fulfillment

- **Total Order Volume:** **50,000** placed orders generating **₹33,527,479.00** in gross food demand and **₹33,792,554.85** in customer billed cash (`subtotal + delivery_fee - discount_amount + tip_amount`).
- **Realized Fulfillment:** **45,516** orders were successfully delivered (**91.03% fulfillment rate**), generating **₹30,522,897.00** in Delivered Revenue (GMV) and **₹670.60** Average Order Value (AOV; median ₹550.00).
- **Platform Monetization:** **₹6,077,750.46** net platform commission retained exclusively on delivered orders, representing an **Effective Take Rate of 19.91%**.
- **Operational Friction & Leakage (8.97% defect rate):**
  - User cancellations: **2,221** orders (**4.44%**)
  - Restaurant rejections: **1,277** orders (**2.55%**)
  - Post-delivery refunds: **986** orders (**1.97%**)
  - Non-delivered demand accounts for ₹3,004,582.00 in unrealized food subtotal.
- **Discounts & Surgeries:** **38.98%** of placed orders (19,489 orders) applied a coupon (`₹1,455,336.15` total discounts); delivery fees totaled `₹1,303,472.00` and courier tips totaled `₹416,940.00`.

---

## 2. Geography, Cuisines & Merchant Supply

- **Metro Revenue Concentration:** Three markets generate **72.59%** of Delivered GMV across 7 cities:
  - **Bengaluru:** 12,277 delivered orders | **₹8,060,439.00** GMV (3,422 ordering users)
  - **Mumbai:** 11,042 delivered orders | **₹7,573,197.00** GMV (2,993 ordering users)
  - **Delhi NCR:** 10,148 delivered orders | **₹6,520,203.00** GMV (2,801 ordering users)
  - Followed by **Hyderabad** (₹4,077,568.00), **Chennai** (₹1,850,709.00), **Kolkata** (₹1,306,733.00), and **Pune** (₹1,134,048.00).
- **Cuisine & Pricing Tier Leaders:**
  - Top cuisines by Delivered GMV: **Pizza & Italian** (₹4,202,731.00), **Biryani** (₹4,172,946.00), **Healthy & Salads** (₹3,991,104.00), and **Chinese** (₹3,965,333.00).
  - Mid-range (`$$`) restaurants capture **52.55%** of Delivered GMV (`₹16,040,150.00` across 24,006 delivered orders), ahead of budget (`$`: `₹7,444,548.50`) and premium (`$$$`: `₹7,038,198.50`).
- **Merchant Supply:** Out of **350** onboarded restaurants (**332** active), top partners include *Grand Bistro* (₹338,126.00 GMV), *Golden Corner* (₹309,733.50), and *Zaika Tavern* (₹292,592.00). Top-grossing dish is *Special Mutton Biryani* (₹600,048.00 delivered revenue across 1,327 units).

---

## 3. Customer Lifecycle, Cohort Retention & RFM Segmentation

- **Activation & Repeat Behavior:**
  - **15,000** registered users $\to$ **12,494** ordering customers (**83.29% activation rate**).
  - **8,608** repeat customers (≥2 placed orders, **68.90% repeat customer rate**); **3,886** single-order customers; **2,506** non-purchasers.
  - **Acquisition & Platform Mix:** Android leads device share (**10,152** users, 67.68%) over iOS (4,055) and Web (793). Organic (4,382), Google Search (3,789), and Instagram Ads (3,094) are the top acquisition channels.
  - **Monthly Delivered Repeat Trend (`[Monthly Repeat Customers]`):** Grows steadily as the customer base matures from **25** repeat delivered buyers in `2025-01` to **1,725** in `2025-07` and **4,750** in `2025-12`.
- **Cohort Retention Matrix (`analytics.v_customer_cohort_retention`):**
  - Evaluated across **78 valid cohort-month cells** (`M0` to `M11`) bounded strictly between **13.97%** (`2025-02` M0) and **57.95%** (`2025-12` M0).
  - Earlier acquisition cohorts stabilize at ~28%–37% active monthly retention through `M6`–`M11` (e.g., `2025-01` maintains 32.10% at `M11`), while later 2025 cohorts exhibit higher initial `M0`/`M1` activation (`2025-10` reaches 49.38% in `M1`; `2025-11` reaches 53.57% in `M1`).
- **RFM Segmentation (`analytics.agg_customer_rfm` as of `2025-12-31`):**
  - **12,126** customers with ≥1 delivered order received RFM scores (summing identically to **₹30,522,897.00** delivered GMV); **2,874** accounts with 0 delivered orders are explicitly classified as `Unclassified (No Delivered Orders)`.
  - **Champions** (2,343 customers; **19.32%** of scored base) drive **₹12,764,253.50** (**41.82%** of delivered GMV), while **Loyal Customers** (2,702; **22.28%**) contribute **₹8,020,004.50** (**26.28%**). Combined, these two top segments represent **68.10%** of realized GMV.
  - **Retention Risk Segments:** `Customers Needing Attention` (1,354; ₹4.39M), `Cannot Lose Them` (292; ₹1.15M), `At Risk` (584; ₹0.96M), and `Lost Customers` (1,550) represent key CRM win-back targets.

---

## 4. Sequential Clickstream Funnel & Delivery Operations

- **Session Engagement:** **180,000** sessions averaging **488.2 seconds**; **25,981** bounce sessions (**14.43% bounce rate**).
- **Validated 7-Stage Sequential Funnel (`analytics.agg_conversion_funnel`):**
  1. `1. App Open`: **180,000** sessions (100.00%)
  2. `2. Restaurant Search`: **131,836** sessions (73.24% | step conversion 73.24%)
  3. `3. Restaurant View`: **85,651** sessions (47.58% | step conversion 64.97%)
  4. `4. Menu View`: **54,874** sessions (30.49% | step conversion 64.07%)
  5. `5. Add to Cart`: **50,196** sessions (27.89% | step conversion 91.48%)
  6. `6. Checkout Initiated`: **50,020** sessions (27.79% | step conversion 99.65%)
  7. `7. Order Confirmed`: **50,000** sessions (**27.78%** overall conversion | reconciles 1:1 with 50,000 placed orders)
  - *Primary Friction Point:* Top-of-funnel browsing drop-off occurs between **App Open $\to$ Search $\to$ Restaurant View $\to$ Menu View** (losing 125,126 sessions before menu evaluation). Once users reach **Add to Cart**, 99.61% convert sequentially through confirmation.
- **Delivery SLA Performance (Delivered Orders Only, $n = 45,516$):**
  - **Delivered Within 45 Minutes (SLA):** **26,552 / 45,516 = 58.34%**.
  - **Mean / Median Transit Time:** **41.46 minutes** mean, **41.0 minutes** median (0 missing durations among delivered orders).
  - **Delayed Deliveries:** 18,964 orders (>45m, 41.66%), including **4,780** extreme delays (>60m, **10.50%**).
  - **City Delivery Parity:** City-level delivered averages cluster tightly between **41.22 mins** (Hyderabad) and **41.57 mins** (Bengaluru) because synthetic courier dispatch draws transit time uniformly (`18–65` mins) across markets while order volumes vary significantly (12,277 in Bengaluru vs. 1,730 in Pune).

---

## 5. A/B Experimentation Results & Business Implications

Both experiments passed **Sample Ratio Mismatch (SRM)** checks (`chi-square < 3.841`, ~50/50 split across **10,000** distinct users with 0 overlap) and were evaluated strictly on **post-exposure conversions** (`order_timestamp >= assigned_at`; **7,764** converted users overall).

| Experiment ID | Campaign Name | Control ($n$ / Conv / Rate) | Treatment ($n$ / Conv / Rate) | Abs. Diff (pp) | $z$-Score | Two-Tailed $p$-Value | Statistical Decision ($\alpha = 0.05$) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `EXP_CHECKOUT_ONE_CLICK` | One-Click Instant Checkout Flow | 2,515 / 1,934 / **76.90%** | 2,521 / 1,959 / **77.71%** | **+0.81 pp** | `+0.685` | **0.4934** | **Fail to Reject $H_0$** (Not significant) |
| `EXP_DYNAMIC_DELIVERY_FEE` | Dynamic Delivery Fee Display | 2,485 / 1,943 / **78.19%** | 2,479 / 1,928 / **77.77%** | **-0.42 pp** | `-0.354` | **0.7237** | **Fail to Reject $H_0$** (Not significant) |

### Business Implications
- Neither experiment produced a statistically significant conversion uplift at the 95% confidence level ($|z| < 1.96$, $p > 0.05$). Observed differences (+0.81 pp and -0.42 pp) are statistically indistinguishable from random sampling noise.
- **Recommended Action:** **Do not ship either variant globally** based on conversion uplift alone. In `EXP_CHECKOUT_ONE_CLICK`, sequential funnel metrics already show 99.65% cart-to-checkout and 99.96% checkout-to-order conversion among sequential funnel users, leaving minimal late-stage checkout friction to capture. Product teams should focus future tests higher up the funnel (search relevance, restaurant discovery, and delivery ETA reduction, where 41.66% of delivered orders currently breach the 45-minute SLA).
