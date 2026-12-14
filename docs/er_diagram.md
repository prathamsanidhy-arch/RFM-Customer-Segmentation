# Entity-Relationship Diagram: Online Retail RFM Star Schema

The analytical database uses a star schema centered on `fact_transactions` linked to three dimension tables (`dim_customers`, `dim_products`, and `dim_date`).

```mermaid
erDiagram
    dim_customers {
        TEXT customer_id PK
        TEXT customer_name
        TEXT email
        TEXT country
        TEXT signup_date
    }

    dim_products {
        TEXT stock_code PK
        TEXT description
        TEXT category
        REAL unit_price
    }

    dim_date {
        INTEGER date_key PK
        TEXT full_date UK
        INTEGER year
        INTEGER quarter
        INTEGER month
        TEXT month_name
        INTEGER day_of_month
        INTEGER day_of_week
        INTEGER is_weekend
    }

    fact_transactions {
        INTEGER transaction_id PK
        TEXT invoice_no
        TEXT customer_id FK
        TEXT stock_code FK
        INTEGER date_key FK
        TEXT invoice_date
        TEXT country
        INTEGER quantity
        REAL unit_price
        REAL total_amount
    }

    dim_customers ||--o{ fact_transactions : "places"
    dim_products ||--o{ fact_transactions : "included in"
    dim_date ||--o{ fact_transactions : "occurs on"
```

## Schema Notes

| Table | Role | Primary Key | Foreign Keys | Key Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `dim_customers` | Customer master dimension | `customer_id` | — | Non-empty `customer_id`, `country` |
| `dim_products` | Product catalog dimension | `stock_code` | — | `unit_price > 0` |
| `dim_date` | Calendar date dimension | `date_key` (`YYYYMMDD`) | — | Valid `quarter` (1–4), `month` (1–12), `is_weekend` (0/1) |
| `fact_transactions` | Cleaned sales line-item facts | `transaction_id` | `customer_id`, `stock_code`, `date_key` | `quantity > 0`, `unit_price > 0`, `total_amount > 0` |
