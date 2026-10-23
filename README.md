# BitePulse — Food Delivery Product Analytics & Consumer Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.11.9-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18.6-336791.svg)](https://www.postgresql.org/)
[![Power BI](https://img.shields.io/badge/Power_BI-Desktop-F2C811.svg)](https://powerbi.microsoft.com/)
[![License](https://img.shields.io/badge/License-Proprietary-gray.svg)](#)

## Executive Summary

**BitePulse** is an enterprise-grade product analytics and consumer intelligence platform tailored for on-demand food delivery ecosystems. The platform provides end-to-end analytical infrastructure—from synthetic clickstream and transactional event ingestion to relational data warehousing in PostgreSQL, modular SQL KPI modeling, and executive Power BI semantic models with DAX measures.

> [!NOTE]
> **Synthetic Data Statement**: All data utilized within this project is generated deterministically using Python's standard library (`random.seed(42)`). No personally identifiable information (PII) or proprietary commercial data is used. The synthetic data replicates real-world consumer behavior distributions, seasonal lunch/dinner demand spikes, acquisition cohort decay curves, and multi-step checkout funnels.

---

## Technology Stack

- **Data Generation & Orchestration**: Python 3.11.9, `random`, `datetime`, `uuid` (Deterministic standard library engine with seed `42`)
- **Data Processing & Storage**: `pandas` (v2.1.0+), `numpy`, `pyarrow`, `duckdb` (Parquet storage)
- **Database & Data Warehouse**: PostgreSQL 18.6, `SQLAlchemy`, `psycopg2-binary`
- **Analytics & SQL Modeling**: PostgreSQL DDL, CTEs, Window Functions, Funnel Modeling, Cohort Analysis
- **Business Intelligence**: Microsoft Power BI Desktop, DAX (Data Analysis Expressions), Star Schema
- **Testing & Verification**: `pytest`, `pydantic`

---

## Planned Analytical Modules

1. **Conversion Funnel Analytics**:
   - Tracking progression across 6 distinct funnel stages: `app_open` $\rightarrow$ `search_restaurant` $\rightarrow$ `view_restaurant` $\rightarrow$ `view_menu_item` $\rightarrow$ `add_to_cart` $\rightarrow$ `initiate_checkout` $\rightarrow$ `order_confirmed`.
   - Identifying drop-off velocity by device family, acquisition channel, and cuisine vertical.
2. **Cohort Retention & Churn Dynamics**:
   - Monthly acquisition cohort retention matrices (Month 0 through Month 11).
   - Inactivity scoring, dormant user detection, and churn risk segmentation.
3. **Customer Value & RFM Segmentation**:
   - Recency, Frequency, and Monetary (RFM) clustering.
   - Identification of VIP power users, loyal regulars, promiser segments, and churn risks.
4. **Experimentation & A/B Testing**:
   - Randomized controlled trial evaluation (Control vs. Treatment variants).
   - Hypothesis testing on conversion rate lift, checkout drop-off, and Average Order Value (AOV).
5. **Merchant & Delivery Operations Performance**:
   - Restaurant fulfillment times, order cancellation rates, partner ratings, and commission yields.

---

## Planned Data Architecture & Schema

The data model follows a relational star schema structure:
- **Dimension Tables**:
  - `dim_users`: Demographics, acquisition channels, status, signup chronology.
  - `dim_restaurants`: Merchant profiles, cuisines, pricing tiers, commission rates.
  - `dim_menu_items`: Menu catalogs, categories, pricing, item tags.
  - `dim_date`: Complete calendar dimension with fiscal and weekend attributes.
- **Fact Tables**:
  - `fct_sessions`: User browsing sessions, device attribution, duration.
  - `fct_events`: Granular clickstream actions with session and item context.
  - `fct_orders`: Completed and cancelled transactions, monetary totals, discounts, fees, tips.
  - `fct_order_items`: Line-item breakdown of all baskets.
  - `fct_experiment_assignments`: A/B testing exposure and variant allocation.

---

## Implementation Roadmap

- [x] **Milestone 01: Project Inspection & Scoping** — Workspace assessment, requirements analysis, model design.
- [x] **Milestone 02: Scaffolding & Environment Setup** — Repository layout, Git initialization, environment configuration, dependency definition.
- [ ] **Milestone 03: Synthetic Data Generation Engine** — Reproducible Python data generator with business logic and seasonal distributions.
- [ ] **Milestone 04: Data Transformation & Storage** — Normalized Parquet generation in `data/processed/`.
- [ ] **Milestone 05: Data Quality & Test Suite** — Automated assertions for PK/FK integrity, chronological ordering, and balance reconciliation.
- [ ] **Milestone 06: PostgreSQL Schema & Ingestion** — DDL implementation, constraints, indexes, and bulk loading into `bitepulse_db`.
- [ ] **Milestone 07: Analytical SQL Suite** — Production-ready SQL models for funnels, cohorts, RFM, churn, and A/B tests.
- [ ] **Milestone 08: Power BI Semantic Model & DAX** — Star schema modeling, measure tables, and DAX calculations.
- [ ] **Milestone 09: Comprehensive Documentation & Delivery** — Architecture diagrams, data dictionary, and KPI handbook.

---

## Quickstart & Environment Setup

1. **Clone or navigate to the repository**:
   ```bash
   cd C:\Users\shubh\Downloads\BitePulse
   ```
2. **Review configuration template**:
   ```bash
   copy .env.example .env
   # Update .env with your local PostgreSQL credentials
   ```
3. **Verify installed dependencies**:
   ```bash
   pip list
   ```
4. **Run test suite (once tests are implemented)**:
   ```bash
   pytest
   ```
