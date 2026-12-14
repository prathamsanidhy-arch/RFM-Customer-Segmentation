# Problem Statement: Customer Segmentation Using RFM Analysis

## Problem Statement

E-commerce and retail businesses often treat all customers the same in their marketing campaigns because raw transaction logs do not directly show which buyers are loyal, new, or at risk of leaving. Without a clear, data-driven way to group customers by purchase behavior, marketing teams waste budget on broad promotions while missing chances to retain high-value shoppers and reactivate lapsed ones. This project applies Recency, Frequency, and Monetary (RFM) analysis on historical transaction data to turn raw order records into clear customer segments and actionable retention insights.

## Measurable Objectives

1. **Data Cleaning & Quality Logging:** Clean raw transaction records into `data/clean/` by removing or flagging invalid rows (such as missing customer IDs, cancelled orders, and non-positive quantities or prices) and log 100% of data quality checks and row counts in `reports/data_quality_log.csv`.
2. **RFM Scoring & Segmentation:** Compute Recency, Frequency, and Monetary metrics for 100% of valid customers, assign quantile-based scores (1–5 scale), and map every customer to a clearly defined RFM segment (such as Champions, Loyal Customers, Potential Loyalists, At Risk, and Lost).
3. **SQL & KPI Reporting:** Load cleaned transactions and RFM segment outputs into SQLite, execute analytical SQL queries (with Oracle SQL compatibility notes) to generate CSV outputs in `reports/sql_outputs/`, and export verified metrics to `reports/kpis.json` without hardcoding any KPI values.
4. **Interactive Exploration & Test Verification:** Deliver an interactive Streamlit dashboard (`app/`), a Power BI report (`.pbix`), and an automated `pytest` suite (`tests/`) that achieves a 100% pass rate recorded in `reports/test_results.csv`.

## Business Questions

1. **Who are our highest-value customers?** Which segment generates the largest share of total revenue and order volume, and how many customers belong to the "Champions" and "Loyal Customers" groups?
2. **Which customers are at risk of churning?** Which previously active or high-spending buyers have high recency gaps (haven't purchased recently) and need targeted win-back campaigns?
3. **How is revenue distributed across RFM segments?** Does a small share of top-tier segments drive most of the business revenue, and what is the average monetary value per customer in each segment?
4. **What does purchase frequency look like across the customer base?** How many customers are one-time buyers versus repeat purchasers, and which "Potential Loyalists" can be nudged toward repeat orders?
5. **How have order trends and customer activity changed over time?** Are monthly revenue, active customer counts, and average order values growing, seasonal, or declining?
6. **Which geographic markets or product categories contribute most to high-value segments?** Do top segments concentrate in specific countries, regions, or product lines?
7. **What targeted marketing actions fit each segment?** Which specific outreach strategies (loyalty rewards, upsell bundles, reactivation discounts, or onboarding sequences) should be paired with each RFM segment?
