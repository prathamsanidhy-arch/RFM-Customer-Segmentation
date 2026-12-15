# Software Requirements Specification (SRS): Customer Segmentation Using RFM Analysis

**GitHub Repository:** https://github.com/prathamsanidhy-arch/RFM-Customer-Segmentation  
**Submitted By:** Pratham Agarwal (B.Tech 2nd Year CSE, ABES Engineering College)  

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional and non-functional requirements for the **Customer Segmentation Using RFM Analysis** system. It serves as the shared reference for development, SQL reporting, dashboard design, and automated testing.

### 1.2 Scope
The system ingests raw retail transaction records from `data/raw/`, validates and cleans the records into `data/clean/`, calculates customer-level Recency (R), Frequency (F), and Monetary (M) metrics, assigns scores and business segments, stores results in SQLite, exports summary KPIs and SQL query outputs to `reports/`, and presents insights through a Streamlit app and a Power BI (`.pbix`) dashboard.

### 1.3 Intended Audience
- **Data Analysts / Engineers:** Implementing the Python pipeline, SQL queries, and tests.
- **Marketing & Business Stakeholders:** Reviewing customer segments, KPIs, and retention recommendations.[]
- **Reviewers / Evaluators:** Verifying requirements coverage, data quality logs, and test results.

### 1.4 Definitions & Acronyms
- **RFM:** Recency (days since last purchase), Frequency (count of distinct orders), Monetary (total spend).
- **KPI:** Key Performance Indicator stored dynamically in `reports/kpis.json`.
- **SRS:** Software Requirements Specification.

---

## 2. Users, Assumptions, and Constraints

### 2.1 Target Users
- **Marketing Manager:** Uses segment summaries and dashboards to plan retention, loyalty, and reactivation campaigns.
- **Data Analyst:** Runs the pipeline, inspects `reports/data_quality_log.csv` and `reports/sql_outputs/`, and explores trends in `notebooks/` or Power BI.
- **Developer / QA Reviewer:** Maintains `src/` and `sql/`, executes `pytest`, and confirms outputs in `reports/test_results.csv`.

### 2.2 Assumptions
- Raw transaction data is available locally in `data/raw/` in tabular format (e.g., CSV or Excel) with customer, invoice/order, date, quantity, and unit price fields.
- A consistent reference snapshot date (typically one day after the maximum transaction date in the cleaned dataset) is used to calculate Recency.
- All monetary calculations use a single consistent currency present in the source dataset.

### 2.3 Constraints
- **Technology Stack:** Must use Python (`pandas`, `matplotlib`/`seaborn`, `sqlite3`, `streamlit`, `pytest`), SQLite with Oracle SQL compatibility comments, and Power BI (`.pbix`).
- **Strict Data Rule:** KPI numbers must never be invented or hardcoded in documentation, dashboards, or scripts; all reported metrics must be read from `reports/kpis.json`, `reports/data_quality_log.csv`, and `reports/test_results.csv`.
- **Local Execution:** Pipeline scripts must run locally without requiring external cloud databases or paid APIs.

---

## 3. Functional Requirements

| ID | Requirement | Description | Priority |
| :--- | :--- | :--- | :--- |
| **FR1** | **Raw Data Ingestion** | The system shall read raw transaction files from `data/raw/` and verify that required columns (customer ID, invoice/order ID, date, quantity, unit price) are present. | High |
| **FR2** | **Data Cleaning & Quality Logging** | The system shall handle missing customer IDs, duplicate rows, cancelled/return transactions, and non-positive quantities or unit prices, write cleaned data to `data/clean/`, and record row counts per rule in `reports/data_quality_log.csv`. | High |
| **FR3** | **RFM Metric Calculation** | The system shall aggregate cleaned transactions by customer ID to compute Recency (days since last purchase), Frequency (distinct invoice/order count), and Monetary (total spend). | High |
| **FR4** | **RFM Scoring & Segmentation** | The system shall score R, F, and M on a 1–4 scale (where 4 represents best recency, highest frequency, and highest spend) and assign each customer a clearly defined segment label (e.g., Champions, Loyal Customers, Potential Loyalists, At Risk, Lost). | High |
| **FR5** | **SQLite Storage & SQL Queries** | The system shall load cleaned transactions and RFM customer tables into a local SQLite database (`sqlite3`), execute analytical queries stored in `sql/` (annotated with Oracle SQL compatibility comments), and export results as CSVs to `reports/sql_outputs/`. | High |
| **FR6** | **Dynamic KPI Export** | The system shall compute summary KPIs (such as customer counts, total revenue, segment shares, and RFM averages) directly from processed data and write them to `reports/kpis.json`. | High |
| **FR7** | **Static Visualizations** | The system shall generate clear `matplotlib`/`seaborn` charts (e.g., segment distribution, revenue share by segment, RFM heatmaps/scatter plots) saved under `reports/`. | Medium |
| **FR8** | **Streamlit Interactive Dashboard** | The system shall provide a Streamlit application in `app/` allowing users to filter by segment, inspect dynamic KPIs from `reports/kpis.json`, view charts, and search/download customer segment lists. | High |
| **FR9** | **Power BI Reporting Support** | The system shall provide clean, BI-ready CSV exports and a Power BI (`.pbix`) dashboard summarizing RFM segments and revenue metrics. | Medium |
| **FR10** | **Automated Testing & Result Logging** | The system shall include `pytest` tests in `tests/` validating data cleaning rules, RFM calculations, segment coverage, and report schemas, and record pass/fail outcomes in `reports/test_results.csv`. | High |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement | Target / Standard |
| :--- | :--- | :--- | :--- |
| **NFR1** | **Data Integrity** | No KPI values may be hardcoded in reports, apps, or README files; every metric must trace back to generated report files. | 100% traceability to `reports/kpis.json`, `reports/data_quality_log.csv`, and `reports/test_results.csv` |
| **NFR2** | **Reproducibility** | Running the pipeline twice on the same input file in `data/raw/` must produce identical cleaned data, RFM segments, and KPI values. | Deterministic output across repeated runs |
| **NFR3** | **Performance** | Data cleaning, RFM scoring, SQLite loading, and KPI export should complete promptly on a standard developer workstation. | Pipeline execution under 60 seconds for typical retail datasets (up to ~1M rows) |
| **NFR4** | **Portability & SQL Compatibility** | SQL scripts executed against SQLite must include clear comments noting any syntax adjustments needed for Oracle SQL (e.g., date functions, `NTILE`, `NVL`/`COALESCE`). | 100% of `.sql` files in `sql/` include Oracle SQL compatibility notes |
| **NFR5** | **Usability** | Charts, Streamlit views, and Power BI visuals must use plain labels, readable legends, and clear segment descriptions for non-technical users. | Zero overlapping labels; clear titles and units on all visuals |
| **NFR6** | **Maintainability & Code Quality** | Python source code in `src/` shall be modular, documented with concise docstrings, and verified immediately after changes. | All `.py` scripts execute with zero runtime errors |

---

## 5. Acceptance Criteria

The project is accepted when all of the following conditions are verified:

1. **Folder & File Structure:** All required directories (`data/raw`, `data/clean`, `src`, `sql`, `reports/sql_outputs`, `notebooks`, `app`, `tests`, `docs`) exist and contain their respective deliverables.
2. **Data Quality Transparency:** `reports/data_quality_log.csv` is generated and accurately reflects raw row counts, excluded/flagged counts per cleaning rule, and final clean row counts.
3. **Complete RFM Coverage:** Every valid customer in the cleaned dataset receives non-null R, F, and M values, valid 1–4 scores, and a valid RFM segment assignment.
4. **SQL Verification:** All SQL files in `sql/` execute cleanly against SQLite, produce non-empty CSV files in `reports/sql_outputs/`, and contain Oracle SQL compatibility comments.
5. **KPI Accuracy:** `reports/kpis.json` is generated programmatically from the final dataset, and both the Streamlit app and documentation reference these exact values without hardcoding.
6. **Dashboard Functionality:** The Streamlit app (`app/`) launches cleanly with no errors, renders charts and tables accurately, and filters customer segments interactively; the Power BI `.pbix` file opens cleanly with connected data tables.
7. **Automated Test Pass:** Running `pytest` passes 100% of test cases in `tests/` and logs the execution summary to `reports/test_results.csv`.
