# BitePulse — System Architecture & Data Pipeline

## 1. System Overview

BitePulse is architected as a modular, local-first product analytics platform designed to simulate and analyze the complete lifecycle of food delivery consumers, sessions, orders, and behavioral telemetry.

```mermaid
flowchart TD
    subgraph DataGeneration ["1. Synthetic Generation Engine"]
        SG["generator.py (Seed=42)"] --> RawCSV["data/raw/*.csv"]
    end

    subgraph ETLPipeline ["2. Validation & Processing Layer"]
        RawCSV --> ValEngine["Validation & Integrity Checks (pytest)"]
        ValEngine --> ParquetStore["data/processed/*.parquet"]
    end

    subgraph DataWarehouse ["3. Relational Data Warehouse"]
        ParquetStore --> DBLoader["src/database/loader.py"]
        DBLoader --> Postgres["PostgreSQL (bitepulse_db)"]
        Postgres --> SQLModels["sql/analysis/*.sql"]
    end

    subgraph Presentation ["4. Business Intelligence"]
        Postgres --> PBI["Power BI Desktop (Star Schema)"]
        PBI --> DAXMeasures["DAX Semantic Models & Dashboards"]
    end
```

---

## 2. Component Architecture

### Layer 1: Synthetic Event & Transaction Generation (`src/data_generation/`)
- Pure Python deterministic generation engine adhering to `RANDOM_SEED = 42`.
- Generates relational entities across users, restaurants, menu items, user sessions, clickstream events, orders, order items, and A/B test assignments.
- Output: Immutable raw CSV files stored in `data/raw/`.

### Layer 2: Transformation, Typing & Data Quality (`src/validation/`)
- Type coercion, datetime parsing, and categorical standardizations using `pandas` and `pyarrow`.
- Automated test assertions enforcing primary key uniqueness, foreign key consistency, chronological sequence rules ($t_{\text{order}} \le t_{\text{delivery}}$), and line-item financial reconciliation.
- Output: Processed, compressed Parquet files stored in `data/processed/`.

### Layer 3: Relational Warehousing (`sql/schema/` & `src/database/`)
- Relational schema deployed to PostgreSQL (`bitepulse_db`).
- Enforces primary key constraints, foreign key referential integrity, and non-null constraints.
- Strategic B-Tree indexes created on timestamp columns, user identifiers, and restaurant foreign keys to optimize analytical query throughput.

### Layer 4: Product Analytics SQL Engine (`sql/analysis/`)
- Standardized, repeatable SQL models written using Common Table Expressions (CTEs) and window functions.
- Modules:
  - Funnel drop-off analysis
  - Cohort retention matrices
  - RFM segmentation
  - Churn prediction indicators
  - A/B testing statistical comparison
  - Partner restaurant efficiency

### Layer 5: Semantic Modeling & Executive BI (`powerbi/`)
- Power BI Desktop report connected directly to PostgreSQL relational tables or processed Parquet extracts.
- Star schema with 1-to-many single-directional relationships from dimensions to fact tables.
- Standardized DAX measures organized in dedicated measure tables.
