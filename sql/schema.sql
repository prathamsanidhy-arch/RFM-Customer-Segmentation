-- =============================================================================
-- Star Schema for Online Retail RFM Customer Segmentation (SQLite)
-- Includes Oracle SQL compatibility and migration notes in comments.
-- =============================================================================

-- SQLite enforces foreign keys only when explicitly enabled per connection.
-- Oracle SQL: Foreign key constraints are enabled by default; omit PRAGMA.
PRAGMA foreign_keys = ON;

-- Oracle SQL migration note:
-- In Oracle < 23ai, replace DROP TABLE IF EXISTS with a PL/SQL block catching ORA-00942,
-- or use: DROP TABLE fact_transactions CASCADE CONSTRAINTS;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_customers;

-- -----------------------------------------------------------------------------
-- Dimension: dim_customers
-- -----------------------------------------------------------------------------
-- Oracle SQL migration note:
--   TEXT       -> VARCHAR2(100) / VARCHAR2(255)
--   signup_date TEXT -> DATE (store with TO_DATE('YYYY-MM-DD', 'YYYY-MM-DD'))
CREATE TABLE dim_customers (
    customer_id   TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    email         TEXT NOT NULL,
    country       TEXT NOT NULL,
    signup_date   TEXT NOT NULL,
    CONSTRAINT chk_customer_id_nonempty CHECK (LENGTH(TRIM(customer_id)) > 0),
    CONSTRAINT chk_customer_country_nonempty CHECK (LENGTH(TRIM(country)) > 0)
);

-- -----------------------------------------------------------------------------
-- Dimension: dim_products
-- -----------------------------------------------------------------------------
-- Oracle SQL migration note:
--   TEXT       -> VARCHAR2(50) / VARCHAR2(255)
--   REAL       -> NUMBER(10, 2)
CREATE TABLE dim_products (
    stock_code  TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    category    TEXT NOT NULL,
    unit_price  REAL NOT NULL,
    CONSTRAINT chk_prod_stock_nonempty CHECK (LENGTH(TRIM(stock_code)) > 0),
    CONSTRAINT chk_prod_unit_price_pos CHECK (unit_price > 0)
);

-- -----------------------------------------------------------------------------
-- Dimension: dim_date
-- -----------------------------------------------------------------------------
-- Oracle SQL migration note:
--   INTEGER    -> NUMBER(8) / NUMBER(4) / NUMBER(2)
--   full_date TEXT -> DATE
CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,
    full_date    TEXT NOT NULL UNIQUE,
    year         INTEGER NOT NULL,
    quarter      INTEGER NOT NULL,
    month        INTEGER NOT NULL,
    month_name   TEXT NOT NULL,
    day_of_month INTEGER NOT NULL,
    day_of_week  INTEGER NOT NULL,
    is_weekend   INTEGER NOT NULL,
    CONSTRAINT chk_date_year CHECK (year >= 2000),
    CONSTRAINT chk_date_quarter CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_date_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT chk_date_dom CHECK (day_of_month BETWEEN 1 AND 31),
    CONSTRAINT chk_date_dow CHECK (day_of_week BETWEEN 0 AND 6),
    CONSTRAINT chk_date_weekend CHECK (is_weekend IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- Fact Table: fact_transactions
-- -----------------------------------------------------------------------------
-- Oracle SQL migration note:
--   transaction_id INTEGER PRIMARY KEY AUTOINCREMENT
--     -> transaction_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY
--   invoice_date TEXT -> TIMESTAMP or DATE
--   REAL -> NUMBER(12, 2)
CREATE TABLE fact_transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no     TEXT NOT NULL,
    customer_id    TEXT NOT NULL,
    stock_code     TEXT NOT NULL,
    date_key       INTEGER NOT NULL,
    invoice_date   TEXT NOT NULL,
    country        TEXT NOT NULL,
    quantity       INTEGER NOT NULL,
    unit_price     REAL NOT NULL,
    total_amount   REAL NOT NULL,
    CONSTRAINT chk_tx_invoice_nonempty CHECK (LENGTH(TRIM(invoice_no)) > 0),
    CONSTRAINT chk_tx_quantity_pos CHECK (quantity > 0),
    CONSTRAINT chk_tx_unit_price_pos CHECK (unit_price > 0),
    CONSTRAINT chk_tx_total_amount_pos CHECK (total_amount > 0),
    CONSTRAINT fk_tx_customer FOREIGN KEY (customer_id) REFERENCES dim_customers (customer_id),
    CONSTRAINT fk_tx_product  FOREIGN KEY (stock_code)  REFERENCES dim_products  (stock_code),
    CONSTRAINT fk_tx_date     FOREIGN KEY (date_key)    REFERENCES dim_date      (date_key)
);

-- Helpful analytical indexes (valid in both SQLite and Oracle SQL)
CREATE INDEX idx_fact_tx_customer ON fact_transactions (customer_id);
CREATE INDEX idx_fact_tx_product  ON fact_transactions (stock_code);
CREATE INDEX idx_fact_tx_date     ON fact_transactions (date_key);
CREATE INDEX idx_fact_tx_invoice  ON fact_transactions (invoice_no);
