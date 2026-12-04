# BitePulse — Food Delivery Product Analytics & Consumer Intelligence Platform

**Live Analytics Website:** [https://bitepulse-website.vercel.app/](https://bitepulse-website.vercel.app/) • **GitHub Repository:** [https://github.com/shubh201203/bitepulse](https://github.com/shubh201203/bitepulse)

**BitePulse** is an end-to-end food delivery product analytics platform spanning deterministic data generation, automated ETL and data quality validation, relational warehousing in PostgreSQL, statistical SQL modeling, and a 6-page Power BI Desktop semantic model (`.pbip`).

> [!NOTE]
> **Synthetic Data Disclosure:** All 1,612,787 records covering **January 1 – December 31, 2025** are deterministically generated (`random.seed(42)`) across 7 Indian metropolitan food-delivery markets without any real customer PII or proprietary commercial data.

---

## Business Problem & Objectives

On-demand food delivery marketplaces balance three competing operational pressures: top-of-funnel session conversion, fulfillment reliability within SLA targets, and long-term customer retention without margin dilution. **BitePulse** solves these analytical needs through:
1. **Strict Financial & Operational Governance:** Separating gross inbound demand (Placed Orders) from realized fulfillment (Delivered GMV), with exact integer-paise rollup reconciliation across line items.
2. **End-to-End Customer Intelligence:** Modeling monthly signup cohort decay (`M0`–`M11`), quintile RFM lifecycle segmentation, and prior-history monthly repeat purchasing.
3. **Conversion Funnel & SLA Diagnostics:** Tracking sequential distinct-session drop-offs (`app_open` $\to$ `order_confirmed`) and 45-minute delivery SLA compliance.
4. **Statistical Experimentation Rigor:** Validating product A/B tests with Sample Ratio Mismatch (SRM) checks, post-exposure attribution (`order_timestamp >= assigned_at`), and two-proportion $z$-tests.

---

## Technology Stack

- **Data Engineering & ETL:** Python 3.11, `pandas`, `numpy`, `pyarrow` (Snappy Parquet), `duckdb`, `pydantic`
- **Data Warehouse & SQL:** PostgreSQL (`bitepulse_db`, `analytics` schema), DDL constraints, CTEs, Window Functions, Statistical Views
- **Business Intelligence:** Power BI Desktop (`2.139.1678.0`, `.pbip` format), Power Query M, TMSL Star Schema (13 core relationships), 70+ DAX Measures
- **Statistical & Automated Testing:** `scipy`, `pytest` (**119 passing automated tests**)

---

## Architecture Overview

Raw extraction CSVs flow through Pandas schema normalization and quarantine validation into Parquet storage, then load idempotently into PostgreSQL (`analytics` schema). Pre-aggregated PostgreSQL views serve Power BI via Power Query M alongside dimensional star-schema tables with `TREATAS`-safe cross-filtering.

See full architecture diagram and relationship table in [`docs/PROJECT_ARCHITECTURE.md`](docs/PROJECT_ARCHITECTURE.md).

---

## Dataset & Warehouse Scale (2025 Full Year)

| Warehouse Table (`analytics`) | Grain | Records | Primary Key | Purpose |
| :--- | :--- | ---: | :--- | :--- |
| `dim_users` | 1 row / customer | **15,000** | `user_id` | Demographics, channel, signup cohort (`YYYY-MM`) |
| `dim_restaurants` | 1 row / merchant | **350** | `restaurant_id` | City, cuisine, pricing tier, commission rate (`332` active) |
| `dim_menu_items` | 1 row / menu dish | **5,000** | `item_id` | Dish category, vegetarian flag, unit price |
| `fct_sessions` | 1 row / app session | **180,000** | `session_id` | Platform, referrer medium, duration, bounce flag |
| `fct_orders` | 1 row / order | **50,000** | `order_id` | Terminal status, subtotal, commission, delivery minutes |
| `fct_order_items` | 1 row / line item | **115,952** | `order_item_id` | Dish quantities & line subtotals (zero fan-out) |
| `fct_events` | 1 row / click event | **1,236,485** | `event_id` | Timestamped clickstream actions across 9 event types |
| `fct_experiment_assignments` | 1 row / user test | **10,000** | `assignment_id` | 50/50 control/treatment exposure (`2` A/B campaigns) |
| **Total Warehouse Records** | — | **1,612,787** | — | Plus `dim_date` (365 days) & **4 analytical serving views** |

### PostgreSQL Analytical Serving Views
- `analytics.v_customer_cohort_retention` — 78 monthly signup cohort retention cells (`M0`–`M11`)
- `analytics.agg_customer_rfm` — 15,000 customer RFM profiles as of `2025-12-31` (`12,126` scored + `2,874` unclassified)
- `analytics.agg_conversion_funnel` — 7 sequential clickstream conversion stages (`180,000` $\to$ `50,000`)
- `analytics.agg_experiment_results` — 4 pre-aggregated `(experiment_id, variant)` rows with post-exposure conversion, lift, $z$-score, and $p$-value

---

## Verified Key Findings (2025)

- **Fulfillment & Monetization:** **50,000** placed orders $\to$ **45,516** delivered orders (**91.03% fulfillment rate**), generating **₹30,522,897.00** Delivered GMV (**₹670.60 AOV**), **₹6,077,750.46** platform commission (**19.91% effective take rate**), and an 8.97% combined defect rate (`4.44%` user cancelled, `2.55%` restaurant cancelled, `1.97%` refunded).
- **Customer Activation & Retention:** **83.29%** activation (`12,494 / 15,000` ordering users) and **68.90%** overall repeat rate (`8,608` repeat buyers); monthly delivered repeat buyers scale from **25** (`2025-01`) to **4,750** (`2025-12`).
- **RFM Value Concentration:** Across **12,126** scored delivered buyers (`₹30,522,897.00` total GMV), **Champions** (19.32% of customers) + **Loyal Customers** (22.28%) generate **68.10%** of realized GMV.
- **Sequential Conversion Funnel:** Strict timestamp progression yields **27.78%** end-to-end session conversion (`180,000` App Open $\to$ `131,836` Search $\to$ `85,651` Restaurant View $\to$ `54,874` Menu View $\to$ `50,196` Add to Cart $\to$ `50,020` Checkout $\to$ `50,000` Order Confirmed).
- **Delivery SLA (Delivered Orders Only):** **58.34%** delivered within 45 minutes (`26,552 / 45,516`), mean **41.46 mins** (median **41.0 mins**), and **10.50%** delayed beyond 60 minutes (`4,780`).
- **A/B Testing Outcomes (Post-Exposure `order_timestamp >= assigned_at`):** **10,000** assigned users (`7,764` converted; `77.64%`):
  - `EXP_CHECKOUT_ONE_CLICK`: Control **76.90%** (`1,934/2,515`) vs. Treatment **77.71%** (`1,959/2,521`), **+0.81 pp**, $z = +0.685$, $p = 0.4934$ — **Not significant** ($\alpha = 0.05$).
  - `EXP_DYNAMIC_DELIVERY_FEE`: Control **78.19%** (`1,943/2,485`) vs. Treatment **77.77%** (`1,928/2,479`), **-0.42 pp**, $z = -0.354$, $p = 0.7237$ — **Not significant** ($\alpha = 0.05$).

Full analytical deep dive: [`docs/ANALYTICS_FINDINGS.md`](docs/ANALYTICS_FINDINGS.md) | Methodologies & formulas: [`docs/KPI_DEFINITIONS.md`](docs/KPI_DEFINITIONS.md).

---

## Dashboard Gallery (6-Page Power BI Report)

Full visual & measure specifications: [`docs/DASHBOARDS.md`](docs/DASHBOARDS.md).

| 1. Executive Overview | 2. Sales & Profitability |
| :---: | :---: |
| ![Executive Overview](docs/dashboard_screenshots/page-1-executive-overview.jpg) | ![Sales & Profitability](docs/dashboard_screenshots/page-2-sales-profitability.jpg) |
| **3. Customer Intelligence & Lifecycle** | **4. Restaurant & Menu Performance** |
| ![Customer Intelligence & Lifecycle](docs/dashboard_screenshots/page-3-customer-intelligence.jpg) | ![Restaurant & Menu Performance](docs/dashboard_screenshots/page-4-restaurant-menu-performance.jpg) |
| **5. Funnel & Delivery Operations** | **6. Retention & Experimentation** |
| ![Funnel & Delivery Operations](docs/dashboard_screenshots/page-5-funnel-delivery-operations.jpg) | ![Retention & Experimentation](docs/dashboard_screenshots/page-6-retention-experimentation.jpg) |

---

## Quickstart: Installation, ETL, Warehouse & Testing

1. **Setup Python & Local Credentials:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env   # Populate your local PostgreSQL password
   ```
2. **Generate Data, Run ETL & Load PostgreSQL (`bitepulse_db`):**
   ```powershell
   python -m src.data_generation.generator --scale full
   python -m src.etl.pipeline
   python -m src.validation.run_quality_checks --layer all
   python -m src.database.cli --action all
   ```
3. **Run SQL Analytics & Full Test Suite:**
   ```powershell
   python -m src.database.run_analytics --domain all
   python -m pytest -v
   ```
4. **Open Power BI Project:** Open [`powerbi/BitePulse_Analytics.pbip`](powerbi/BitePulse_Analytics.pbip) in Power BI Desktop, enter local PostgreSQL credentials for `localhost:5432` / `bitepulse_db`, and click **Refresh**.

Complete step-by-step setup & troubleshooting: [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md).

---

## Repository Structure

```text
BitePulse/
├── config/                         # Pydantic environment configuration (no secrets)
├── data/                           # Raw CSVs & processed Snappy Parquet/CSV (gitignored)
├── docs/                           # Architecture, dictionary, KPIs, findings, screenshots
│   ├── dashboard_screenshots/      # 6 verified Power BI Desktop dashboard screenshots
│   ├── ANALYTICS_FINDINGS.md       # Verified 2025 quantitative metrics & A/B conclusions
│   ├── DASHBOARDS.md               # Page-by-page Power BI visual & insight guide
│   ├── KPI_DEFINITIONS.md          # SQL & DAX metric definitions and population rules
│   ├── PROJECT_ARCHITECTURE.md     # End-to-end architecture + Mermaid + 13 relationships
│   ├── REPRODUCIBILITY.md          # Fresh Windows setup & troubleshooting guide
│   └── data_dictionary.md          # Base tables, calendar dimension & analytical views
├── powerbi/                        # PBIP project, TMSL semantic model, M queries, DAX
├── reports/                        # Machine-readable data quality audit outputs
├── sql/                            # Warehouse DDL/views (schema/) & 6 domain suites (analysis/)
├── src/                            # data_generation/, etl/, validation/, database/
└── tests/                          # 10 pytest suites (119 automated validation & parity tests)
```

---

## Limitations & Future Enhancements

- **Synthetic Dispatch Uniformity:** Courier transit durations were sampled uniformly (`18–65` minutes for delivered orders) across all cities, resulting in near-identical city-level average delivery times (`41.22–41.57` mins) rather than city-specific congestion profiles.
- **Static Snapshot Window:** Data covers calendar year 2025; adding incremental daily ingestion partitions and city/peak-hour congestion modeling are natural next extensions.
- **Backup Directories:** Local Power BI recovery backups (`powerbi/BitePulse_Analytics.Report.bak/` and `.recovery_backup/`) remain excluded from production report loading and can be archived prior to remote repository publishing.
