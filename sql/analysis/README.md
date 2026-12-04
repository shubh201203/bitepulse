# BitePulse — Analytical SQL Suite (`sql/analysis/`)

This directory houses the version-controlled analytical SQL suite for **BitePulse — Food Delivery Product Analytics & Consumer Intelligence Platform**.

All queries are written in ANSI-compliant PostgreSQL 14+ SQL targeting the `analytics` dimensional warehouse schema.

---

## 1. Directory Structure & Inventory

| File | Domain | Key Queries & Metrics |
| :--- | :--- | :--- |
| [`01_executive_kpis.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/01_executive_kpis.sql) | Executive Business Performance | - Annual Top-line KPI summary (Placed vs Delivered GMV, Take-rate, AOV, cancellations)<br>- Monthly executive trend trajectory<br>- Payment method cross-tabulation |
| [`02_restaurant_menu_performance.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/02_restaurant_menu_performance.sql) | Merchant & Menu Intelligence | - Restaurant partner rankings, volume, GMV, and commission contribution %<br>- Cuisine vertical & metro market performance<br>- Menu dish sales, units sold, and dense ranking within category |
| [`03_customer_intelligence_rfm.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/03_customer_intelligence_rfm.sql) | Customer Segmentation & Retention | - Acquisition channel & mobile device economics<br>- Purchase frequency tiers (single-order vs repeat)<br>- Quintile RFM Segmentation Model (Champions, Loyalists, At Risk, Churned)<br>- Monthly Customer Retention Cohort Matrix ($M_0$ to $M_{11}$) |
| [`04_funnel_session_conversion.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/04_funnel_session_conversion.sql) | Funnel & Session Conversion | - Inbound traffic channels, duration, and bounce rate (14.43%)<br>- Behavioral clickstream progression (App Open $\to$ View $\to$ Cart $\to$ Checkout $\to$ Order Confirmed)<br>- Step-by-step drop-offs & checkout abandonment (14.61%)<br>- Session-to-order attribution by referrer |
| [`05_delivery_operations.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/05_delivery_operations.sql) | Delivery Operations & SLA Diagnostics | - Courier transit SLA percentiles (Min 18m, P25 30m, P50 42m, P75 54m, P95 63m, Max 75m)<br>- Operational throughput across meal peak slots (Lunch, Dinner, Late Night)<br>- Cancellation and refund root-cause diagnostics |
| [`06_experimentation_ab_testing.sql`](file:///C:/Users/shubh/Downloads/BitePulse/sql/analysis/06_experimentation_ab_testing.sql) | A/B Testing & Causal Inference | - Sample Ratio Mismatch (SRM) Chi-Square test (p > 0.05, PASS)<br>- Post-exposure conversion rates & relative uplifts<br>- Two-proportion hypothesis test ($z$-score, two-tailed $p$-value)<br>- Statistical decision rules & synthetic data causal disclaimer |

---

## 2. Execution Guide

### Option A: Using the BitePulse Analytics Runner CLI (Recommended)
You can run any domain or all domains directly from the terminal:

```bash
# Execute all analytical suites sequentially
python -m src.database.run_analytics --domain all

# Execute specific analytical domains
python -m src.database.run_analytics --domain executive
python -m src.database.run_analytics --domain restaurant
python -m src.database.run_analytics --domain customer
python -m src.database.run_analytics --domain funnel
python -m src.database.run_analytics --domain delivery
python -m src.database.run_analytics --domain experiment
```

### Option B: Using `psql` Command Line
You can execute raw SQL files via PostgreSQL's interactive terminal:
```bash
psql -h localhost -U postgres -d bitepulse_db -f sql/analysis/01_executive_kpis.sql
```

### Option C: Running the Pytest Analytical Suite
All queries and their mathematical invariants are tested automatically:
```bash
python -m pytest tests/test_analytics_suite.py -v
```

---

## 3. SQL Design & Best Practices

1. **Common Table Expressions (CTEs):** Complex queries break down logic into readable, documented CTE blocks.
2. **Anti-Fan-Out Joins:** Clickstream telemetry, orders, and order items are pre-aggregated at their respective grains prior to joining to eliminate Cartesian row explosion.
3. **Paise-Level Financial Invariants:** Monetary values use `NUMERIC(10,2)` or `NUMERIC(8,2)`. No floating-point roundoff occurs.
4. **Defensive Denominators:** All ratios and percentages wrap denominators with `NULLIF(..., 0)` to guarantee zero division-by-zero errors on empty filters.
5. **Deterministic Tie-Breaking:** Window functions (`DENSE_RANK()`) include primary keys in the `ORDER BY` clause to guarantee deterministic ranking.
