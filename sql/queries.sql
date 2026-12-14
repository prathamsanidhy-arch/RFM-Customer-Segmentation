-- =============================================================================
-- Analytical SQL Queries for RFM Customer Segmentation (SQLite 3.49+)
-- Annotated with Oracle SQL compatibility notes for enterprise migration.
-- =============================================================================

-- @name: 01_customer_rfm_segments
-- Query 1: Customer RFM metrics, NTILE(4) scores (1-4, 4=best), and CASE 5-segment mapping
-- Oracle SQL note:
--   Replace julianday(DATE(x, '+1 day')) - julianday(DATE(y))
--   with: TRUNC(MAX(x) OVER () + 1) - TRUNC(MAX(f.invoice_date))
WITH ref_date AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date
    FROM fact_transactions
),
customer_metrics AS (
    SELECT
        c.customer_id,
        c.customer_name,
        c.country,
        CAST(julianday((SELECT snapshot_date FROM ref_date)) - julianday(DATE(MAX(f.invoice_date))) AS INTEGER) AS recency_days,
        COUNT(DISTINCT f.invoice_no) AS frequency,
        ROUND(SUM(f.total_amount), 2) AS monetary
    FROM fact_transactions f
    JOIN dim_customers c ON f.customer_id = c.customer_id
    GROUP BY c.customer_id, c.customer_name, c.country
),
rfm_scores AS (
    SELECT
        customer_id,
        customer_name,
        country,
        recency_days,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY recency_days DESC, customer_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC, customer_id ASC)     AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC, customer_id ASC)      AS m_score
    FROM customer_metrics
)
SELECT
    customer_id,
    customer_name,
    country,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score || f_score || m_score) AS rfm_code,
    CASE
        WHEN r_score = 4 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 3 AND f_score <= 2 THEN 'Potential Loyalists'
        WHEN r_score = 2 AND f_score >= 2 THEN 'At Risk'
        ELSE 'Lost'
    END AS segment
FROM rfm_scores
ORDER BY monetary DESC, recency_days ASC;


-- @name: 02_rfm_segment_summary
-- Query 2: Segment-level KPI summary (counts, shares, revenue, RFM averages)
-- Oracle SQL note:
--   Window SUM(COUNT(*)) OVER () works identically in Oracle SQL.
WITH ref_date AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date
    FROM fact_transactions
),
customer_metrics AS (
    SELECT
        f.customer_id,
        CAST(julianday((SELECT snapshot_date FROM ref_date)) - julianday(DATE(MAX(f.invoice_date))) AS INTEGER) AS recency_days,
        COUNT(DISTINCT f.invoice_no) AS frequency,
        SUM(f.total_amount) AS monetary
    FROM fact_transactions f
    GROUP BY f.customer_id
),
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY recency_days DESC, customer_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC, customer_id ASC)     AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC, customer_id ASC)      AS m_score
    FROM customer_metrics
),
segmented AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        CASE
            WHEN r_score = 4 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 3 AND f_score <= 2 THEN 'Potential Loyalists'
            WHEN r_score = 2 AND f_score >= 2 THEN 'At Risk'
            ELSE 'Lost'
        END AS segment
    FROM rfm_scored
)
SELECT
    segment,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(recency_days), 2) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_frequency,
    ROUND(AVG(monetary), 2) AS avg_monetary
FROM segmented
GROUP BY segment
ORDER BY total_revenue DESC;


-- @name: 03_country_revenue_performance
-- Query 3: Country-level revenue, customer count, orders, and average order value
-- Oracle SQL note:
--   Standard ANSI JOIN and GROUP BY; compatible with Oracle SQL without changes.
SELECT
    c.country,
    COUNT(DISTINCT c.customer_id) AS customer_count,
    COUNT(DISTINCT f.invoice_no)  AS order_count,
    SUM(f.quantity)               AS total_units,
    ROUND(SUM(f.total_amount), 2) AS total_revenue,
    ROUND(SUM(f.total_amount) / COUNT(DISTINCT f.invoice_no), 2) AS avg_order_value
FROM fact_transactions f
JOIN dim_customers c ON f.customer_id = c.customer_id
GROUP BY c.country
ORDER BY total_revenue DESC;


-- @name: 04_category_product_performance
-- Query 4: Product category performance and revenue share
-- Oracle SQL note:
--   Standard ANSI JOIN, GROUP BY, and SUM() OVER (); compatible with Oracle SQL.
SELECT
    p.category,
    COUNT(DISTINCT p.stock_code)  AS active_skus,
    COUNT(DISTINCT f.invoice_no)  AS order_count,
    SUM(f.quantity)               AS total_units,
    ROUND(SUM(f.total_amount), 2) AS total_revenue,
    ROUND(100.0 * SUM(f.total_amount) / SUM(SUM(f.total_amount)) OVER (), 2) AS revenue_share_pct
FROM fact_transactions f
JOIN dim_products p ON f.stock_code = p.stock_code
GROUP BY p.category
ORDER BY total_revenue DESC;


-- @name: 05_monthly_revenue_trends
-- Query 5: Monthly revenue trends and month-over-month growth using LAG()
-- Oracle SQL note:
--   printf('%04d-%02d', d.year, d.month) -> TO_CHAR(d.full_date, 'YYYY-MM') or LPAD(...)
--   LAG() window syntax is identical in Oracle SQL.
WITH monthly_sales AS (
    SELECT
        d.year,
        d.month,
        printf('%04d-%02d', d.year, d.month) AS year_month,
        COUNT(DISTINCT f.invoice_no)  AS order_count,
        COUNT(DISTINCT f.customer_id) AS active_customers,
        ROUND(SUM(f.total_amount), 2) AS monthly_revenue
    FROM fact_transactions f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.month
)
SELECT
    year_month,
    order_count,
    active_customers,
    monthly_revenue,
    LAG(monthly_revenue) OVER (ORDER BY year, month) AS prev_month_revenue,
    ROUND(
        CASE
            WHEN LAG(monthly_revenue) OVER (ORDER BY year, month) IS NULL THEN NULL
            ELSE 100.0 * (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year, month))
                 / LAG(monthly_revenue) OVER (ORDER BY year, month)
        END,
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY year, month;


-- @name: 06_customer_repeat_purchase_gaps
-- Query 6: Repeat purchase gap (days between consecutive orders) per customer using LAG()
-- Oracle SQL note:
--   julianday(order_date) - julianday(prev_order_date) -> TRUNC(order_date) - TRUNC(prev_order_date)
WITH customer_orders AS (
    SELECT
        f.customer_id,
        c.customer_name,
        c.country,
        f.invoice_no,
        MIN(DATE(f.invoice_date)) AS order_date,
        ROUND(SUM(f.total_amount), 2) AS order_total
    FROM fact_transactions f
    JOIN dim_customers c ON f.customer_id = c.customer_id
    GROUP BY f.customer_id, c.customer_name, c.country, f.invoice_no
),
order_gaps AS (
    SELECT
        customer_id,
        customer_name,
        country,
        invoice_no,
        order_date,
        order_total,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, invoice_no) AS prev_order_date,
        CAST(
            julianday(order_date) - julianday(
                LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, invoice_no)
            ) AS INTEGER
        ) AS gap_days
    FROM customer_orders
)
SELECT
    customer_id,
    customer_name,
    country,
    COUNT(*) AS total_orders,
    COUNT(gap_days) AS repeat_intervals,
    ROUND(AVG(gap_days), 2) AS avg_gap_days,
    MIN(gap_days) AS min_gap_days,
    MAX(gap_days) AS max_gap_days,
    ROUND(SUM(order_total), 2) AS total_spend
FROM order_gaps
GROUP BY customer_id, customer_name, country
HAVING COUNT(*) >= 2
ORDER BY total_orders DESC, avg_gap_days ASC;


-- @name: 07_segment_repeat_gaps
-- Query 7: Repeat purchase gap and revenue comparison across the 5 RFM segments
-- Oracle SQL note:
--   Replace julianday differences with Oracle DATE subtraction (TRUNC(d1) - TRUNC(d2)).
WITH ref_date AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date
    FROM fact_transactions
),
customer_orders AS (
    SELECT
        f.customer_id,
        f.invoice_no,
        MIN(DATE(f.invoice_date)) AS order_date,
        SUM(f.total_amount) AS order_total
    FROM fact_transactions f
    GROUP BY f.customer_id, f.invoice_no
),
order_gaps AS (
    SELECT
        customer_id,
        invoice_no,
        order_date,
        order_total,
        CAST(
            julianday(order_date) - julianday(
                LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, invoice_no)
            ) AS INTEGER
        ) AS gap_days
    FROM customer_orders
),
customer_gap_summary AS (
    SELECT
        customer_id,
        CAST(julianday((SELECT snapshot_date FROM ref_date)) - julianday(MAX(order_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT invoice_no) AS frequency,
        SUM(order_total) AS monetary,
        AVG(gap_days) AS customer_avg_gap_days
    FROM order_gaps
    GROUP BY customer_id
),
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        customer_avg_gap_days,
        NTILE(4) OVER (ORDER BY recency_days DESC, customer_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC, customer_id ASC)     AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC, customer_id ASC)      AS m_score
    FROM customer_gap_summary
),
segmented AS (
    SELECT
        customer_id,
        frequency,
        monetary,
        customer_avg_gap_days,
        CASE
            WHEN r_score = 4 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 3 AND f_score <= 2 THEN 'Potential Loyalists'
            WHEN r_score = 2 AND f_score >= 2 THEN 'At Risk'
            ELSE 'Lost'
        END AS segment
    FROM rfm_scored
)
SELECT
    segment,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN frequency >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(AVG(customer_avg_gap_days), 2) AS avg_repeat_gap_days,
    SUM(frequency) AS total_orders,
    ROUND(SUM(monetary), 2) AS total_revenue
FROM segmented
GROUP BY segment
ORDER BY total_revenue DESC;
