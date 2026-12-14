# Project Report: Customer Segmentation Using RFM Analysis

**Project Title:** Customer Segmentation Using RFM Analysis  
**Technology Stack:** Python (`pandas`, `numpy`, `matplotlib`, `streamlit`), SQLite (`sqlite3`) with Oracle SQL compatibility notes, Jupyter Notebook, Power BI Desktop Guide  
**Data Window:** `2024-01-08` to `2025-12-30` (Snapshot Date: `2025-12-31`, `24` months)

---

## Abstract

Retail and e-commerce organizations accumulate large volumes of transaction logs, yet raw invoice records do not directly distinguish loyal high-value buyers from one-time shoppers or customers at risk of churning. This project implements a complete, reproducible analytics pipeline that applies Recency, Frequency, and Monetary (RFM) segmentation to historical Online Retail transaction data. Starting from deterministically generated raw datasets (`seed=42`) containing realistic data anomalies, the pipeline audits and cleans records into a normalized star schema in SQLite (with Oracle SQL migration notes), computes `NTILE(4)` RFM scores and 5 business segments in both SQL and Python, verifies 100% numeric parity across all outputs, and presents interactive analytics via Jupyter Notebook, Streamlit, and a 3-page Power BI design guide. Across `996` active RFM customers, `5,588` clean orders, and `\$1,873,294.55` in clean revenue, **Champions** account for `15.36%` of customers (`153`) while driving `46.39%` (`\$869,092.25`) of total revenue, whereas **At Risk** customers represent `24.50%` (`244`) of the base and `\$400,973.80` (`21.40%`) in revenue requiring targeted win-back retention.

---

## 1. Introduction

### 1.1 Background & Problem Statement
E-commerce and retail businesses often treat all customers the same in their marketing campaigns because raw transaction logs do not directly show which buyers are loyal, new, or at risk of leaving. Without a clear, data-driven way to group customers by purchase behavior, marketing teams waste budget on broad promotions while missing chances to retain high-value shoppers and reactivate lapsed ones. This project applies Recency, Frequency, and Monetary (RFM) analysis on historical transaction data to turn raw order records into clear customer segments and actionable retention insights (see [00_problem_statement.md](00_problem_statement.md)).

### 1.2 Objectives
1. **Data Cleaning & Quality Logging:** Clean raw transaction, customer, and product files into `data/clean/` and record every cleaning rule and row count in `reports/data_quality_log.csv`.
2. **RFM Scoring & Segmentation:** Compute customer-level Recency, Frequency, and Monetary metrics, assign `1–4` `NTILE(4)` scores, and map every active customer into 5 actionable segments.
3. **SQL Analytics & Python Parity:** Load cleaned data into a SQLite star schema (annotated for Oracle SQL migration), execute 7 analytical SQL queries to `reports/sql_outputs/`, and verify 100% match against Python and `reports/kpis.json`.
4. **Dashboards & Automated Verification:** Deliver an interactive Streamlit dashboard, a 3-page Power BI implementation guide, a documented Jupyter notebook, and automated tests logged in `reports/test_results.csv`.

### 1.3 Scope
The system covers end-to-end batch data generation, cleaning, star-schema modeling, SQL/Python RFM segmentation, static and interactive visualization, and automated validation. Real-time streaming ingestion, predictive ML churn scoring, and live CRM campaign dispatch are outside the scope (see [01_Synopsis.md](01_Synopsis.md)).

---

## 2. Methodology: RFM Framework

RFM analysis evaluates customer value along three behavioral dimensions calculated relative to the snapshot date `2025-12-31` (`max(InvoiceDate) + 1 day`):

- **Recency (`recency_days`):** Days elapsed since a customer's most recent clean purchase. Lower days indicate fresher engagement.
- **Frequency (`frequency`):** Count of distinct clean `InvoiceNo` orders placed by the customer.
- **Monetary (`monetary`):** Total clean spend (`SUM(Quantity * UnitPrice)`) across all orders.

### 2.1 Quantile Scoring (`NTILE(4)`)
Each metric is bucketed into quartiles (`1` to `4`, where `4` is best) with deterministic `customer_id ASC` tie-breaking:
- `r_score`: `NTILE(4) OVER (ORDER BY recency_days DESC, customer_id ASC)`
- `f_score`: `NTILE(4) OVER (ORDER BY frequency ASC, customer_id ASC)`
- `m_score`: `NTILE(4) OVER (ORDER BY monetary ASC, customer_id ASC)`

### 2.2 Five-Segment Mapping Rules
Using `CASE` logic in SQL (`sql/queries.sql`) and matching Python logic (`src/04_analysis_charts.py`), customers are assigned to 5 mutually exclusive segments:

| Segment | Rule Definition | Business Meaning |
| :--- | :--- | :--- |
| **Champions** | `r_score = 4 AND f_score >= 3 AND m_score >= 3` | Most recent, frequent, and highest-spending buyers |
| **Loyal Customers** | `r_score >= 3 AND f_score >= 3` (excluding Champions) | Consistent repeat buyers with strong engagement |
| **Potential Loyalists** | `r_score >= 3 AND f_score <= 2` | Recent customers with growth potential for repeat orders |
| **At Risk** | `r_score = 2 AND f_score >= 2` | Previously active repeat buyers who have not ordered recently |
| **Lost** | All remaining combinations (`r_score = 1` or `r_score = 2, f_score = 1`) | Long-lapsed or low-frequency dormant accounts |

---

## 3. System Architecture & Star Schema

### 3.1 Pipeline Workflow
The orchestrated runner [run_all.py](../run_all.py) executes five stages sequentially:
1. [src/01_generate_data.py](../src/01_generate_data.py): Generates raw CSVs (`seed=42`) and [docs/Data_Dictionary.xlsx](Data_Dictionary.xlsx).
2. [src/02_clean_data.py](../src/02_clean_data.py): Cleans data into `data/clean/` and logs quality actions to `reports/data_quality_log.csv`.
3. [src/03_load_sql.py](../src/03_load_sql.py): Builds `data/clean/rfm_retail.db` from [sql/schema.sql](../sql/schema.sql) and runs 7 queries in [sql/queries.sql](../sql/queries.sql) into `reports/sql_outputs/`.
4. [src/04_analysis_charts.py](../src/04_analysis_charts.py): Computes Python RFM, verifies 100% SQL parity, writes `reports/kpis.json`, `reports/manual_20_check.csv`, and 4 PNG charts.
5. [tests/test_pipeline.py](../tests/test_pipeline.py): Runs automated integrity tests and writes `reports/test_results.csv`.

### 3.2 Relational Star Schema
Defined in [sql/schema.sql](../sql/schema.sql) and illustrated in [docs/er_diagram.md](er_diagram.md), the star schema enforces `PRAGMA foreign_keys = ON`, primary keys, foreign keys, `CHECK` constraints (`quantity > 0`, `unit_price > 0`, `total_amount > 0`), and analytical indexes:
- `dim_customers` (`customer_id` PK)
- `dim_products` (`stock_code` PK)
- `dim_date` (`date_key` PK)
- `fact_transactions` (`transaction_id` PK; FKs to `dim_customers`, `dim_products`, `dim_date`)

Oracle SQL migration comments inside [sql/schema.sql](../sql/schema.sql) and [sql/queries.sql](../sql/queries.sql) document type mappings (`TEXT` -> `VARCHAR2`, `AUTOINCREMENT` -> `IDENTITY`, `REAL` -> `NUMBER(12,2)`) and date-arithmetic equivalents (`julianday` -> `TRUNC(date)` subtraction).

---

## 4. Data Generation & Data Quality Audit

### 4.1 Raw Data & Quality Cleaning Log
Raw CSV files in `data/raw/` were generated with injected duplicates, missing customer IDs, negative quantities (refunds), mixed/unparseable date formats, and inconsistent country names. Every cleaning action applied by `src/02_clean_data.py` is recorded verbatim in `reports/data_quality_log.csv`:

| Issue | Rule Applied | Rows Affected |
| :--- | :--- | ---: |
| `customers.csv: Duplicate customer rows` | Drop exact duplicates and duplicate CustomerID keeping first | 15 |
| `customers.csv: Inconsistent country names` | Normalize country aliases (UK/U.K., USA/U.S.A., DE, EIRE, etc.) to canonical names | 209 |
| `customers.csv: Mixed signup date formats` | Standardize non-ISO valid dates to YYYY-MM-DD | 114 |
| `products.csv: Duplicate product rows` | Drop exact duplicates and duplicate StockCode keeping first | 5 |
| `transactions.csv: Exact duplicate rows` | Drop exact duplicate transaction line items | 280 |
| `transactions.csv: Missing CustomerID` | Drop transactions without a valid CustomerID | 450 |
| `transactions.csv: Negative quantities / refunds` | Exclude rows with Quantity <= 0 or C-prefixed cancellation invoices | 320 |
| `transactions.csv: Non-ISO valid date formats` | Standardize DD/MM/YYYY, YYYY/MM/DD, and MM-DD-YYYY formats to YYYY-MM-DD HH:MM:SS | 500 |
| `transactions.csv: Unparseable bad InvoiceDate values` | Drop rows where InvoiceDate cannot be parsed into a valid datetime | 85 |
| `transactions.csv: Inconsistent country names` | Normalize country aliases (UK/U.K., USA/U.S.A., DE, EIRE, etc.) to canonical names | 2,837 |

After cleaning, `1,000` master customers, `120` products, and `15,028` valid transaction line items remained in `data/clean/`. The `320` excluded raw refund rows represented `1,978` units and `\$36,456.85` in absolute refund value (`reports/kpis.json`).

---

## 5. SQL Analytics & Verification

All 7 analytical queries in [sql/queries.sql](../sql/queries.sql) executed cleanly against SQLite and produced CSVs in `reports/sql_outputs/`:
1. `01_customer_rfm_segments.csv` (`996` active customers; `4` master customers had no surviving valid transactions after cleaning)
2. `02_rfm_segment_summary.csv` (5-segment aggregation with customer and revenue shares)
3. `03_country_revenue_performance.csv` (country-level revenue, order counts, and average order value)
4. `04_category_product_performance.csv` (category revenue and unit sales)
5. `05_monthly_revenue_trends.csv` (`24` months using `LAG()` for month-over-month revenue growth)
6. `06_customer_repeat_purchase_gaps.csv` (`848` repeat customers analyzed via `LAG()` order date intervals)
7. `07_segment_repeat_gaps.csv` (segment-level repeat customer counts and mean repeat purchase gap days)

`src/04_analysis_charts.py` verified `all_matched: true` across all 7 SQL output CSVs (`reports/kpis.json`), and [reports/manual_20_check.csv](../reports/manual_20_check.csv) confirmed `exact_match=True` for `20/20` sampled customers (`4` per segment).

---

## 6. Results & Visual Analysis

### 6.1 Overall KPIs (`reports/kpis.json`)

| KPI | Exact Value |
| :--- | :--- |
| Total Master Customers | `1,000` |
| Active RFM Customers | `996` |
| Total Clean Orders | `5,588` |
| Total Clean Line Items | `15,028` |
| Total Units Sold | `102,441` |
| Total Clean Revenue | `\$1,873,294.55` |
| Average Order Value (AOV) | `\$335.24` |
| Average Customer Lifetime Value (CLV) | `\$1,880.82` |
| Repeat Customers (`>= 2` orders) | `848` (`85.14%`) |
| Overall Average Repeat Purchase Gap | `56.77` days |
| Top Country | `United Kingdom` (`\$1,128,502.80`) |
| Top Product Category | `Lighting` (`\$444,698.50`) |
| Peak Revenue Month | `2025-12` (`\$148,041.00`) |

### 6.2 Segment Performance (`reports/kpis.json`)

| Segment | Customers | Customer Share % | Total Revenue | Revenue Share % | Avg Recency (Days) | Avg Frequency | Avg Monetary | Repeat Customers | Avg Repeat Gap (Days) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Champions** | 153 | 15.36% | \$869,092.25 | 46.39% | 12.69 | 11.30 | \$5,680.34 | 153 | 48.93 |
| **At Risk** | 244 | 24.50% | \$400,973.80 | 21.40% | 107.93 | 6.36 | \$1,643.34 | 244 | 66.60 |
| **Loyal Customers** | 119 | 11.95% | \$396,198.20 | 21.15% | 36.35 | 8.96 | \$3,329.40 | 119 | 55.19 |
| **Lost** | 254 | 25.50% | \$136,504.60 | 7.29% | 397.42 | 2.89 | \$537.42 | 177 | 58.23 |
| **Potential Loyalists** | 226 | 22.69% | \$70,525.70 | 3.76% | 29.20 | 2.24 | \$312.06 | 155 | 48.59 |

### 6.3 Generated Visual Reports
Four labeled charts were generated in `reports/`:
- **Monthly Revenue Trend:** [01_monthly_revenue_trend.png](../reports/01_monthly_revenue_trend.png) — tracks `24` monthly revenue totals peaking in `2025-12` (`\$148,041.00`).
- **Revenue by Country:** [02_revenue_by_country.png](../reports/02_revenue_by_country.png) — shows geographic concentration led by `United Kingdom` (`\$1,128,502.80`).
- **RFM Segment Distribution:** [03_rfm_segment_distribution.png](../reports/03_rfm_segment_distribution.png) — contrasts customer headcount vs. revenue contribution across the 5 segments.
- **Refund Analysis:** [04_refund_analysis.png](../reports/04_refund_analysis.png) — summarizes the `320` excluded refund rows (`1,978` units, `\$36,456.85`) across product categories.

---

## 7. Interactive Dashboards & BI Integration

- **Streamlit Application ([app/streamlit_app.py](../app/streamlit_app.py)):** Provides 4 sidebar filters (RFM Segment, Country, Product Category, Order Date Range), 4 dynamic KPI metric cards referenced against `reports/kpis.json`, 3 interactive Altair charts (Segment Revenue/Customers, Monthly Revenue Trend, Recency vs. Monetary Scatter), a CSV-downloadable customer table, and an expandable data quality audit table.
- **Jupyter Notebook ([notebooks/Analysis.ipynb](../notebooks/Analysis.ipynb)):** Presents a step-by-step reproducible walkthrough with markdown explanations preceding all 9 executable code cells.
- **Power BI Guide ([docs/powerbi_guide.md](powerbi_guide.md)):** Documents loading `data/clean/*.csv` and `01_customer_rfm_segments.csv`, configuring star-schema relationships, defining 12 DAX KPI measures, and assembling a 3-page report (Executive Overview, RFM Segmentation Deep Dive, and Customer Detail drill-through).

---

## 8. Testing & Quality Assurance

All automated validation checks in [tests/test_pipeline.py](../tests/test_pipeline.py) passed (`6 / 6 PASS`), as recorded in `reports/test_results.csv`:

| Test Case | Status | Verified Details |
| :--- | :--- | :--- |
| `test_no_duplicate_keys` | PASS | Unique PKs verified (`customers=1000`, `products=120`, `rfm=996`) |
| `test_no_missing_required_fields` | PASS | Zero nulls/blanks across `28` required columns |
| `test_valid_ranges` | PASS | All domain ranges valid (`tx=15028`, `rfm=996`, `segments=5`) |
| `test_python_revenue_equals_sql_revenue` | PASS | Exact revenue parity confirmed across Python, SQLite, SQL CSVs, and `kpis.json` (`\$1,873,294.55`) |
| `test_referential_integrity` | PASS | Zero FK violations across CSVs and SQLite star schema (`customers`, `products`, `date`) |
| `test_reports_and_artifacts_exist` | PASS | Verified `7` report artifacts and `20/20` `manual_20_check` matches |

---

## 9. Conclusion & Future Work

### 9.1 Conclusion
The project demonstrates a complete, verifiable RFM analytics workflow that bridges raw transactional data quality engineering, relational SQL warehousing, Python verification, and interactive visualization. Revenue concentration is strong: **Champions** (`15.36%` of customers) and **Loyal Customers** (`11.95%` of customers) together contribute `67.54%` (`\$1,265,290.45`) of total clean revenue, while **At Risk** (`24.50%` of customers, `\$400,973.80` revenue, average recency `107.93` days) represents the highest-leverage retention opportunity.

### 9.2 Actionable Recommendations
- **Retain Champions (`153` customers):** Offer VIP early access, loyalty tiers, and referral programs to safeguard their `46.39%` revenue share.
- **Win Back At-Risk Buyers (`244` customers):** Trigger personalized reactivation offers before recency widens beyond their historical `66.60`-day repeat cycle.
- **Convert Potential Loyalists (`226` customers):** Use second-purchase incentives timed around their `48.59`-day average repeat window to lift frequency (`2.24` orders).
- **Upsell Loyal Customers (`119` customers):** Promote cross-category bundles (`Lighting` and complementary home lines).
- **Optimize Lost Segment Spend (`254` customers):** Limit acquisition/retargeting budget to low-cost automated campaigns given `397.42`-day average recency.

### 9.3 Future Work
- Integrate automated scheduled refreshes (cron/orchestrator) and CRM webhook exports.
- Extend RFM with Customer Lifetime Value (CLV) probabilistic forecasting (BG/NBD + Gamma-Gamma).
- Package the Power BI `.pbix` workbook directly in Power BI Desktop following [docs/powerbi_guide.md](powerbi_guide.md).

---

## 10. References

1. Hughes, A. M. (1994). *Strategic Database Marketing*. Probus Publishing (RFM Segmentation Framework).
2. Python Software Foundation. *Python 3.13 & sqlite3 Standard Library Documentation*. https://docs.python.org/3/
3. The pandas development team. *pandas Documentation*. https://pandas.pydata.org/docs/
4. Hunter, J. D. *Matplotlib: Visualization with Python*. https://matplotlib.org/
5. SQLite Consortium. *SQLite Window Functions (`NTILE`, `LAG`) & Foreign Key Support*. https://www.sqlite.org/docs.html
6. Oracle Corporation. *Oracle SQL Language Reference (Analytic Functions & Data Types)*. https://docs.oracle.com/en/database/
7. Streamlit Inc. *Streamlit Documentation & AppTest*. https://docs.streamlit.io/
8. Microsoft Learn. *Power BI Desktop Star Schema & DAX Reference*. https://learn.microsoft.com/en-us/power-bi/
