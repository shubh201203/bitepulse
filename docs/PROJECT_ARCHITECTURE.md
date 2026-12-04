# BitePulse — End-to-End Project Architecture

> [!NOTE]
> **Synthetic Data Notice:** All BitePulse datasets are generated deterministically (`random.seed(42)`) across January 1, 2025 – December 31, 2025 to model Indian food-delivery marketplace behavior without exposing any real customer or merchant PII.

---

## 1. End-to-End Pipeline Architecture

BitePulse implements an end-to-end local product analytics stack flowing from deterministic Python data generation through relational warehousing in PostgreSQL to a star-schema Power BI semantic model and six interactive dashboards.

```mermaid
flowchart LR
    subgraph L1["1. Synthetic Data Layer"]
        GEN["Python Generator<br/>(src/data_generation/, seed=42)"] --> RAW["Immutable Raw CSVs<br/>(data/raw/, 1.61M rows)"]
    end

    subgraph L2["2. ETL & Quality Assurance"]
        RAW --> ETL["Python / Pandas ETL<br/>(src/etl/pipeline.py)"]
        ETL --> PARQ["Typed Parquet & Clean CSV<br/>(data/processed/)"]
        ETL --> QUAR["Quarantine Logs<br/>(data/processed/quarantine/)"]
        PARQ --> VAL["Data Quality Engine<br/>(src/validation/)"]
    end

    subgraph L3["3. PostgreSQL Warehouse"]
        PARQ --> LOAD["Idempotent COPY Loader<br/>(src/database/cli.py)"]
        DDL["Warehouse DDL<br/>(sql/schema/01_create_warehouse_schema.sql)"] --> PG[("PostgreSQL: bitepulse_db<br/>schema: analytics")]
        LOAD --> PG
        PG --> SQL["6 Domain SQL Suites<br/>(sql/analysis/01..06_*.sql)"]
        PG --> VIEWS["4 Analytical Views<br/>(cohort, RFM, funnel, experiment)"]
    end

    subgraph L4["4. Power BI Semantic Layer"]
        PG --> PQ["Power Query M<br/>(powerbi/power_query_m/all_queries.m)"]
        VIEWS --> PQ
        PQ --> BIM["TMSL Star Schema Model<br/>(model.bim: 13 core relationships)"]
        BIM --> DAX["65+ DAX Measures<br/>(_Measures & KPI Helpers)"]
        DAX --> PBI["6-Page PBIP Report<br/>(BitePulse_Analytics.pbip)"]
    end
```

---

## 2. Layer-by-Layer Architecture Breakdown

### Layer 1: Deterministic Data Generation (`src/data_generation/`)
- **`generator.py`, `user_generator.py`, `catalog_generator.py`, `session_generator.py`, `event_generator.py`, `order_generator.py`**:
  Produces 8 linked entities totaling **1,612,787 records** across 7 Indian metro markets (`Bengaluru`, `Mumbai`, `Delhi NCR`, `Hyderabad`, `Chennai`, `Kolkata`, `Pune`).
- Enforces **integer paise arithmetic** ($1\text{ INR} = 100\text{ paise}$) so line items (`fct_order_items`) reconcile exactly with order totals (`fct_orders`), and enforces strict chronological order (`signup <= session_start <= events <= order_timestamp < delivery_timestamp <= session_end`).

### Layer 2: ETL & Independent Validation (`src/etl/`, `src/validation/`)
- **`src/etl/pipeline.py`**: Casts raw CSVs into typed schemas, adds derived analytical fields (`signup_cohort_month`, `order_date`, `order_month`, `order_hour`, `is_delivered`, `is_cancelled`, `is_refunded`, `platform_commission`), isolates any invalid rows into `data/processed/quarantine/`, and exports Snappy-compressed `.parquet` alongside clean `.csv`.
- **`src/validation/run_quality_checks.py`**: Independently audits raw and processed layers across schema, referential integrity, chronological, and financial balance invariants, outputting JSON audit reports under `reports/data_quality/`.

### Layer 3: PostgreSQL Warehouse & Analytical Serving Views (`sql/`, `src/database/`)
- **`sql/schema/01_create_warehouse_schema.sql`**: Defines the `analytics` schema with strict `PRIMARY KEY`, `FOREIGN KEY`, and `CHECK` constraints, B-Tree indexes on dates/timestamps/foreign keys, and **4 analytical views** designed to eliminate BI fan-out and expensive client-side DAX row iterations:
  1. `analytics.v_customer_cohort_retention` (78 cohort-month cells)
  2. `analytics.agg_customer_rfm` (15,000 customer lifecycle profiles; 12,126 scored)
  3. `analytics.agg_conversion_funnel` (7 sequential clickstream stages)
  4. `analytics.agg_experiment_results` (4 variant rows with post-exposure attribution and two-proportion $z$-test metrics)
- **`sql/analysis/01_*.sql` – `06_*.sql`**: Production analytical SQL queries executable via `python -m src.database.run_analytics --domain all`.

### Layer 4: Power BI PBIP Semantic Model & Dashboards (`powerbi/`)
- **Power Query M (`powerbi/power_query_m/all_queries.m`)**: Connects via `PostgreSQL.Database("localhost:5432", "bitepulse_db")` using import mode without hardcoded credentials in source control.
- **Star Schema & Unambiguous Filter Propagation (`powerbi/BitePulse_Analytics.Dataset/model.bim`)**:
  - **13 core model relationships** (excluding auto-generated `LocalDateTable_*` hierarchies).
  - Prevents ambiguous paths (`PFE_XL_USERELATIONSHIP_AMBIGUOUS_PATH`) between `dim_restaurants` and `fct_order_items` by keeping `dim_restaurants -> dim_menu_items` inactive/omitted and filtering `dim_menu_items` safely via `TREATAS(VALUES('dim_restaurants'[restaurant_id]), 'dim_menu_items'[restaurant_id])`.
  - Pre-aggregated views (`agg_customer_retention`, `agg_customer_rfm`, `agg_conversion_funnel`, `agg_experiment_results`) sit cleanly as disconnected or helper serving tables to avoid multi-fact cardinality loops and slow Formula Engine callbacks.
- **DAX Measure Layer**: Dedicated `_Measures` display-folder hierarchy plus `Cancellation Categories` helper table powering 65+ validated measures across 6 report pages.

---

## 3. Core Semantic Model Relationships (13 Model Relationships)

| From Table (Many `*`) | From Column | To Table (One `1`) | To Column | Status |
| :--- | :--- | :--- | :--- | :---: |
| `fct_orders` | `order_date` | `dim_date` | `Date` | Active |
| `fct_orders` | `delivery_date` | `dim_date` | `Date` | Inactive (role-playing) |
| `dim_users` | `signup_date` | `dim_date` | `Date` | Inactive (role-playing) |
| `fct_sessions` | `session_date` | `dim_date` | `Date` | Active |
| `fct_events` | `event_date` | `dim_date` | `Date` | Inactive (avoid session/date ambiguity) |
| `fct_experiment_assignments` | `assigned_date` | `dim_date` | `Date` | Active |
| `fct_orders` | `user_id` | `dim_users` | `user_id` | Active |
| `fct_sessions` | `user_id` | `dim_users` | `user_id` | Active |
| `fct_experiment_assignments` | `user_id` | `dim_users` | `user_id` | Active |
| `fct_orders` | `restaurant_id` | `dim_restaurants` | `restaurant_id` | Active |
| `fct_events` | `session_id` | `fct_sessions` | `session_id` | Active |
| `fct_order_items` | `order_id` | `fct_orders` | `order_id` | Active |
| `fct_order_items` | `item_id` | `dim_menu_items` | `item_id` | Active |
