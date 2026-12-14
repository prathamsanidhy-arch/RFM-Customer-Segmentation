# Project Synopsis: Customer Segmentation Using RFM Analysis

## 1. Problem Overview

Retail and e-commerce organizations collect large volumes of order history, yet raw invoice rows do not tell teams which customers are loyal, newly acquired, or slipping away. Sending identical promotions to every buyer reduces campaign return on investment and fails to protect high-value accounts. Using Recency, Frequency, and Monetary (RFM) analysis, this project transforms raw transaction records into structured customer segments and interactive reporting tools that guide targeted retention and growth decisions.

## 2. Objectives

- Build a repeatable data cleaning pipeline that logs all filtering rules and quality counts to `reports/data_quality_log.csv`.
- Calculate customer-level Recency, Frequency, and Monetary scores and assign every valid customer to an interpretable RFM segment.
- Store processed data in SQLite and write analytical SQL queries (documented with Oracle SQL compatibility comments) that save results to `reports/sql_outputs/`.
- Export verified summary metrics dynamically to `reports/kpis.json` so no KPI values are hardcoded in reports or documentation.
- Provide visual and interactive exploration via Python charts, a Streamlit web app, and a Power BI (`.pbix`) dashboard.
- Validate core calculations, data constraints, and output schemas with automated `pytest` checks recorded in `reports/test_results.csv`.

## 3. Scope

### In Scope
- Ingestion, validation, and cleaning of historical retail transaction data stored in `data/raw/`.
- Customer-level RFM feature engineering, 1–5 quantile scoring, and rule-based segment labeling.
- Relational storage in SQLite and analytical queries covering segment breakdown, revenue share, and cohort/time trends.
- Automated generation of `reports/kpis.json`, `reports/data_quality_log.csv`, `reports/test_results.csv`, and `reports/sql_outputs/*.csv`.
- Interactive Streamlit dashboard (`app/`) and Power BI dashboard (`.pbix`) backed by cleaned and segmented outputs.
- Exploratory analysis notebooks (`notebooks/`) and automated unit/data tests (`tests/`).

### Out of Scope
- Real-time streaming ingestion or live e-commerce checkout integration.
- Predictive machine learning churn models or automated email/CRM campaign dispatch.
- Customer personally identifiable information (PII) collection beyond anonymized customer IDs.

## 4. Data Source

The project uses historical retail/e-commerce transaction records placed in `data/raw/`. Typical required fields include:
- **Customer Identifier** (e.g., `CustomerID`) to group orders by buyer.
- **Transaction Identifier** (e.g., `InvoiceNo`) to count distinct purchases and detect cancellations.
- **Transaction Timestamp** (e.g., `InvoiceDate`) to compute Recency relative to the dataset reference snapshot date.
- **Quantity & Unit Price** (e.g., `Quantity`, `UnitPrice`) to calculate line-item revenue (`Quantity * UnitPrice`) for Monetary value.
- **Descriptive Fields** (e.g., `StockCode`, `Description`, `Country`), when present, for category and regional breakdowns.

Cleaned datasets are saved under `data/clean/` for downstream SQL, Python, Streamlit, and Power BI consumption.

## 5. Tools & Tech Stack

| Category | Tools & Technologies |
| :--- | :--- |
| **Programming & Data Processing** | Python (`pandas`, `numpy`) |
| **Visualization** | `matplotlib`, `seaborn` |
| **Database & Querying** | `sqlite3` (SQLite) with Oracle SQL compatibility comments |
| **Interactive App & BI** | Streamlit (`streamlit`), Power BI (`.pbix`) |
| **Testing & Quality** | `pytest` |
| **Exploration & Documentation** | Jupyter Notebooks (`notebooks/`), Markdown (`docs/`) |

## 6. Deliverables

- `docs/` — Problem statement, synopsis, SRS, and supporting project documentation.
- `src/` — Modular Python scripts for data cleaning, RFM calculation, SQL loading, and KPI export.
- `sql/` — SQL scripts for schema setup and business queries (SQLite executable with Oracle SQL notes).
- `data/clean/` — Cleaned transaction and customer RFM segment datasets.
- `reports/` — `kpis.json`, `data_quality_log.csv`, `test_results.csv`, visual charts, and `sql_outputs/` CSV files.
- `notebooks/` — Exploratory data analysis and validation notebooks.
- `app/` — Streamlit interactive customer segmentation dashboard.
- `tests/` — `pytest` test suite verifying cleaning rules, RFM math, and report integrity.
- Power BI dashboard file (`.pbix`) for executive BI reporting.

## 7. Six-Week Project Plan

| Week | Phase | Key Activities | Milestone Output |
| :--- | :--- | :--- | :--- |
| **Week 1** | Setup & Requirements | Set up repository structure, finalize problem statement, synopsis, SRS, and inspect raw data schema. | Project structure, `docs/00_problem_statement.md`, `docs/01_Synopsis.md`, `docs/02_SRS.md` |
| **Week 2** | Data Cleaning & Quality Audit | Implement cleaning pipeline in `src/`, handle missing IDs, returns, and outliers; log quality metrics. | Clean dataset in `data/clean/`, `reports/data_quality_log.csv` |
| **Week 3** | RFM Modeling & Segmentation | Build RFM calculation and 1–5 scoring logic; assign customer segments and explore distributions in `notebooks/`. | Customer RFM table, exploratory notebook, initial segment charts |
| **Week 4** | SQL Analytics & KPI Pipeline | Load clean and RFM tables into SQLite; write SQL queries with Oracle compatibility notes and export KPIs. | `sql/` scripts, `reports/sql_outputs/*.csv`, `reports/kpis.json` |
| **Week 5** | Dashboards & Visualization | Build Streamlit app in `app/`, generate summary plots, and design Power BI `.pbix` dashboard. | Working Streamlit app, publication charts, Power BI `.pbix` |
| **Week 6** | Testing & Final Review | Write and run `pytest` test suite, log results, verify zero hardcoded KPIs, and finalize docs/README. | Passing `tests/`, `reports/test_results.csv`, final review |

## 8. Expected Outcome

At project completion, the organization will have a reproducible, well-tested analytics pipeline that converts raw transaction logs into clear RFM customer segments. Decision-makers will be able to inspect segment performance, revenue concentration, and churn-risk groups through SQL reports, a Streamlit application, and a Power BI dashboard—with every reported metric traced directly to `reports/kpis.json`, `reports/data_quality_log.csv`, and `reports/test_results.csv`.
