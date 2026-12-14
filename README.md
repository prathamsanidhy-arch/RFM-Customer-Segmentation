# Customer Segmentation Using RFM Analysis

An end-to-end data analytics and engineering pipeline that transforms synthetic Online Retail transaction logs into a relational SQLite star schema (with Oracle SQL compatibility notes), computes Recency-Frequency-Monetary (RFM) customer segments in both SQL and Python, validates 100% parity across all metrics, and surfaces interactive dashboards in Streamlit and Power BI.

> All KPI metrics, data quality counts, and test statuses below come directly from [reports/kpis.json](reports/kpis.json), [reports/data_quality_log.csv](reports/data_quality_log.csv), and [reports/test_results.csv](reports/test_results.csv).

---

## Key Metrics Summary

| Metric | Value | Source |
| :--- | :--- | :--- |
| **Snapshot Date** | `2025-12-31` (`2024-01-08` to `2025-12-30`, `24` months) | `reports/kpis.json` |
| **Master Customers / Active RFM Customers** | `1,000` / `996` | `reports/kpis.json` |
| **Clean Orders / Line Items / Units Sold** | `5,588` / `15,028` / `102,441` | `reports/kpis.json` |
| **Total Clean Revenue** | `\$1,873,294.55` | `reports/kpis.json` |
| **Average Order Value / Customer Lifetime Value** | `\$335.24` / `\$1,880.82` | `reports/kpis.json` |
| **Repeat Customers / Repeat Rate** | `848` (`85.14%`), avg gap `56.77` days | `reports/kpis.json` |
| **Excluded Raw Refunds** | `320` rows (`1,978` units, `\$36,456.85`) | `reports/kpis.json` |
| **Top Country / Top Category / Peak Month** | `United Kingdom` (`\$1,128,502.80`) / `Lighting` (`\$444,698.50`) / `2025-12` (`\$148,041.00`) | `reports/kpis.json` |
| **Automated Pipeline Tests** | `6 / 6 PASS` | `reports/test_results.csv` |

---

## RFM Segment Breakdown

| Segment | Customers | Customer Share | Total Revenue | Revenue Share | Avg Recency (Days) | Avg Frequency | Avg Monetary | Repeat Customers | Avg Repeat Gap (Days) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Champions** | 153 | 15.36% | \$869,092.25 | 46.39% | 12.69 | 11.30 | \$5,680.34 | 153 | 48.93 |
| **At Risk** | 244 | 24.50% | \$400,973.80 | 21.40% | 107.93 | 6.36 | \$1,643.34 | 244 | 66.60 |
| **Loyal Customers** | 119 | 11.95% | \$396,198.20 | 21.15% | 36.35 | 8.96 | \$3,329.40 | 119 | 55.19 |
| **Lost** | 254 | 25.50% | \$136,504.60 | 7.29% | 397.42 | 2.89 | \$537.42 | 177 | 58.23 |
| **Potential Loyalists** | 226 | 22.69% | \$70,525.70 | 3.76% | 29.20 | 2.24 | \$312.06 | 155 | 48.59 |

---

## Project Structure

```text
RFM-Customer-Segmentation/
├── app/
│   └── streamlit_app.py             # Interactive Streamlit dashboard (4 KPIs, 3 Altair charts, filters)
├── data/
│   ├── raw/                         # Synthetic raw CSVs (customers.csv, products.csv, transactions.csv)
│   └── clean/                       # Cleaned CSVs + SQLite database (rfm_retail.db)
├── docs/
│   ├── 00_problem_statement.md      # Problem statement, 4 measurable objectives, 7 business questions
│   ├── 01_Synopsis.md               # Project synopsis & 6-week plan
│   ├── 02_SRS.md                    # Software Requirements Specification (FR1–FR10, NFR1–NFR6)
│   ├── 03_Report.md                 # Complete B.Tech project report (Abstract to References)
│   ├── Data_Dictionary.xlsx         # Multi-sheet raw schema & country mapping dictionary
│   ├── er_diagram.md                # Mermaid star-schema ER diagram
│   └── powerbi_guide.md             # 3-page Power BI Desktop setup, DAX measures, and drill-through guide
├── notebooks/
│   └── Analysis.ipynb               # Narrative + code walkthrough matching pipeline analysis
├── reports/
│   ├── sql_outputs/                 # 7 CSV exports from sql/queries.sql
│   ├── data_quality_log.csv         # Exact cleaning counts per rule (10 logged actions)
│   ├── kpis.json                    # Programmatically generated KPIs
│   ├── manual_20_check.csv          # 20-customer Python vs. SQL verification sample
│   ├── test_results.csv             # Automated test results log
│   └── 01..04_*.png                 # 4 labeled matplotlib charts
├── sql/
│   ├── schema.sql                   # Star schema DDL (PK/FK/CHECK + Oracle SQL migration notes)
│   └── queries.sql                  # 7 analytical queries (NTILE(4), CASE, JOIN, GROUP BY, LAG())
├── src/
│   ├── 01_generate_data.py          # Synthetic data generator (seed=42) & Data_Dictionary.xlsx builder
│   ├── 02_clean_data.py             # Data cleaning pipeline & data_quality_log.csv writer
│   ├── 03_load_sql.py               # SQLite loader & 7-query CSV exporter
│   └── 04_analysis_charts.py        # Python RFM scoring, SQL parity check, KPIs, 20-row audit & PNGs
├── tests/
│   └── test_pipeline.py             # Automated validation checks (keys, nulls, ranges, revenue, FKs)
├── run_all.py                       # End-to-end orchestrator (steps 01 through test_pipeline)
└── GEMINI.md                        # Project rules & constraints
```

---

## How to Run

### 1. Execute the Full Pipeline End-to-End
```bash
python run_all.py
```
This runs `src/01_generate_data.py` -> `src/02_clean_data.py` -> `src/03_load_sql.py` -> `src/04_analysis_charts.py` -> `tests/test_pipeline.py`.

### 2. Launch the Interactive Streamlit Dashboard
```bash
streamlit run app/streamlit_app.py
```

### 3. Build the Power BI Report (`.pbix`)
Follow [docs/powerbi_guide.md](docs/powerbi_guide.md) to load `data/clean/*.csv` and `reports/sql_outputs/01_customer_rfm_segments.csv` into Power BI Desktop, link the star schema, add the DAX measures, and build the 3-page report with customer drill-through.

---

## Data Quality & Test Audit Highlights

- **Data Cleaning ([reports/data_quality_log.csv](reports/data_quality_log.csv)):** Handled `15` duplicate customer rows, `209` customer country normalizations, `114` mixed signup dates, `5` duplicate product rows, `280` duplicate transaction lines, `450` missing `CustomerID`s, `320` negative-quantity/refund rows, `500` non-ISO valid dates, `85` unparseable dates, and `2,837` transaction country normalizations.
- **Automated Verification ([reports/test_results.csv](reports/test_results.csv)):** `6 / 6` tests passed (`test_no_duplicate_keys`, `test_no_missing_required_fields`, `test_valid_ranges`, `test_python_revenue_equals_sql_revenue`, `test_referential_integrity`, `test_reports_and_artifacts_exist`), confirming `20/20` exact match in [reports/manual_20_check.csv](reports/manual_20_check.csv) and `7/7` SQL query parity.
