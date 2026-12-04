# BitePulse — Fresh Windows Reproducibility Guide

Follow these steps to reproduce the complete BitePulse pipeline—from raw synthetic generation and PostgreSQL warehousing to automated testing and Power BI Desktop dashboards—on a clean Windows machine.

---

## 1. Prerequisites

- **OS:** Windows 10 / Windows 11 (64-bit)
- **Python:** Python **3.11+** (`python --version`)
- **PostgreSQL:** PostgreSQL **14+** (developed & tested on PostgreSQL **18.6**) with `psql` or pgAdmin
- **Power BI:** Microsoft **Power BI Desktop** (2.139.1678.0 or newer; PBIP support enabled under *Options > Preview features* if on an older build)
- **Git** (optional, for cloning)

---

## 2. Python Environment & Dependencies

Open PowerShell inside the project root (`BitePulse/`):

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install exact required packages (includes pandas, pyarrow, psycopg2-binary, scipy, pytest)
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Environment Variables & Secrets Configuration

Copy `.env.example` to `.env` in the repository root (`BitePulse/.env`) and populate your local PostgreSQL credentials:

```powershell
Copy-Item .env.example .env
```

Edit `.env` locally (never commit `.env` to Git):

```ini
BITEPULSE_DB_HOST=localhost
BITEPULSE_DB_PORT=5432
BITEPULSE_DB_NAME=bitepulse_db
BITEPULSE_DB_USER=postgres
BITEPULSE_DB_PASSWORD=<YOUR_LOCAL_POSTGRES_PASSWORD>
BITEPULSE_RANDOM_SEED=42
```

---

## 4. PostgreSQL Database & Warehouse Setup

### A. Create the Target Database
Using `psql` (or pgAdmin Query Tool):
```sql
CREATE DATABASE bitepulse_db;
```

### B. Verify Connection Safely
```powershell
python -m src.database.cli --action test-conn
```

---

## 5. Data Generation, ETL & Warehouse Ingestion

Run these commands from `BitePulse/`:

```powershell
# 1. Generate deterministic synthetic datasets (1,612,787 rows -> data/raw/)
python -m src.data_generation.generator --scale full

# 2. Execute ETL transformation, type casting & Parquet compression (-> data/processed/)
python -m src.etl.pipeline

# 3. Audit raw and processed data quality independently (-> reports/data_quality/)
python -m src.validation.run_quality_checks --layer all

# 4. Deploy PostgreSQL DDL, analytical views, COPY-load all 8 tables & reconcile invariants
python -m src.database.cli --action all
```

*(Step 4 executes [`sql/schema/01_create_warehouse_schema.sql`](../sql/schema/01_create_warehouse_schema.sql), creating the `analytics` schema, 8 base tables, and all 4 analytical views: `v_customer_cohort_retention`, `agg_customer_rfm`, `agg_conversion_funnel`, and `agg_experiment_results`.)*

---

## 6. SQL Analytics & Automated Test Suite Verification

```powershell
# Execute all 6 SQL analytical domains against PostgreSQL
python -m src.database.run_analytics --domain all

# Run complete automated regression & reconciliation test suite (119 tests)
python -m pytest -v
```

All **119 tests** across data generation, ETL, data quality, warehouse ingestion, cohort retention, RFM segmentation, conversion funnel, delivery SLA, Page 6 repeat/experiments, and Power BI model parity should pass.

---

## 7. Opening & Refreshing the Power BI Project (`.pbip`)

1. Launch **Microsoft Power BI Desktop**.
2. Open `powerbi/BitePulse_Analytics.pbip` (**File > Open report > Browse this device**).
3. When prompted for PostgreSQL credentials for `localhost:5432` / `bitepulse_db`:
   - Select **Database** authentication, enter your local PostgreSQL username and password, and click **Connect** (credentials are stored locally in Power BI Desktop's credential cache, never inside `.pbip` or `.bim` files).
4. Click **Refresh** on the **Home** ribbon to import fresh data from all tables and PostgreSQL analytical views.
5. Inspect all six tabs (`Executive Overview`, `Sales & Profitability`, `Customer Intelligence & Lifecycle`, `Restaurant & Menu Performance`, `Funnel & Delivery Operations`, `Retention & Experimentation`).

---

## 8. Troubleshooting

| Issue | Cause | Resolution |
| :--- | :--- | :--- |
| `pytest` or `python` not recognized | Virtual environment not activated | Run `.\.venv\Scripts\Activate.ps1` or prefix with `python -m pytest`. |
| `ModuleNotFoundError: No module named 'scipy'` | Missing `scipy` from older install | Run `pip install -r requirements.txt` (now includes `scipy>=1.11.0`). |
| PostgreSQL authentication error in CLI/tests | Incorrect password or service stopped | Ensure PostgreSQL Windows service is running and `.env` matches your local `BITEPULSE_DB_USER` / `BITEPULSE_DB_PASSWORD`. |
| Power Query credential prompt in Power BI Desktop | First-time connection on a new machine | Enter Database credentials under **Data source settings > Edit Permissions**; encryption warning for `localhost` can be acknowledged for local development. |
| Changes to `model.bim` not appearing in Power BI | Power BI Desktop overwrote cache on close | Always close Power BI Desktop *before* running external scripts, then reopen `BitePulse_Analytics.pbip`. |
