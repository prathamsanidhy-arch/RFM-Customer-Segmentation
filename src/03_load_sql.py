"""Load cleaned datasets into SQLite star schema and execute analytical SQL queries."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
SQL_DIR = ROOT_DIR / "sql"
OUTPUT_DIR = ROOT_DIR / "reports" / "sql_outputs"
DB_PATH = CLEAN_DIR / "rfm_retail.db"


def build_dim_date(transactions_df: pd.DataFrame) -> pd.DataFrame:
    """Create calendar dimension rows for every unique transaction date."""
    dates = pd.to_datetime(transactions_df["InvoiceDate"]).dt.normalize().drop_duplicates().sort_values()
    dim_date = pd.DataFrame(
        {
            "date_key": dates.dt.strftime("%Y%m%d").astype(int),
            "full_date": dates.dt.strftime("%Y-%m-%d"),
            "year": dates.dt.year.astype(int),
            "quarter": dates.dt.quarter.astype(int),
            "month": dates.dt.month.astype(int),
            "month_name": dates.dt.strftime("%B"),
            "day_of_month": dates.dt.day.astype(int),
            "day_of_week": dates.dt.dayofweek.astype(int),
            "is_weekend": (dates.dt.dayofweek >= 5).astype(int),
        }
    )
    return dim_date.reset_index(drop=True)


def parse_named_queries(queries_path: Path) -> list[tuple[str, str]]:
    """Parse -- @name: <query_name> blocks from sql/queries.sql."""
    text = queries_path.read_text(encoding="utf-8")
    pattern = re.compile(r"^--\s*@name:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    if not matches:
        raise ValueError(f"No '-- @name: ...' markers found in {queries_path}")

    parsed: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        sql_block = text[start:end].strip()
        if sql_block.endswith(";"):
            sql_block = sql_block[:-1].strip()
        parsed.append((name, sql_block))
    return parsed


def load_database(conn: sqlite3.Connection) -> None:
    """Initialize schema and load cleaned dimension and fact tables into SQLite."""
    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.execute("PRAGMA foreign_keys = ON;")

    customers_df = pd.read_csv(CLEAN_DIR / "customers.csv").rename(
        columns={
            "CustomerID": "customer_id",
            "CustomerName": "customer_name",
            "Email": "email",
            "Country": "country",
            "SignupDate": "signup_date",
        }
    )
    products_df = pd.read_csv(CLEAN_DIR / "products.csv").rename(
        columns={
            "StockCode": "stock_code",
            "Description": "description",
            "Category": "category",
            "UnitPrice": "unit_price",
        }
    )
    transactions_df = pd.read_csv(CLEAN_DIR / "transactions.csv")
    dim_date_df = build_dim_date(transactions_df)

    fact_df = pd.DataFrame(
        {
            "invoice_no": transactions_df["InvoiceNo"],
            "customer_id": transactions_df["CustomerID"],
            "stock_code": transactions_df["StockCode"],
            "date_key": pd.to_datetime(transactions_df["InvoiceDate"]).dt.strftime("%Y%m%d").astype(int),
            "invoice_date": transactions_df["InvoiceDate"],
            "country": transactions_df["Country"],
            "quantity": transactions_df["Quantity"].astype(int),
            "unit_price": transactions_df["UnitPrice"].astype(float),
            "total_amount": transactions_df["TotalAmount"].astype(float),
        }
    )

    customers_df.to_sql("dim_customers", conn, if_exists="append", index=False)
    products_df.to_sql("dim_products", conn, if_exists="append", index=False)
    dim_date_df.to_sql("dim_date", conn, if_exists="append", index=False)
    fact_df.to_sql("fact_transactions", conn, if_exists="append", index=False, chunksize=2000)
    conn.commit()

    print(
        f"Loaded SQLite DB ({DB_PATH}): "
        f"dim_customers={len(customers_df)}, dim_products={len(products_df)}, "
        f"dim_date={len(dim_date_df)}, fact_transactions={len(fact_df)}"
    )


def execute_queries(conn: sqlite3.Connection) -> None:
    """Execute all 7 named queries and save outputs to reports/sql_outputs/."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    named_queries = parse_named_queries(SQL_DIR / "queries.sql")

    for name, sql_stmt in named_queries:
        result_df = pd.read_sql_query(sql_stmt, conn)
        out_csv = OUTPUT_DIR / f"{name}.csv"
        result_df.to_csv(out_csv, index=False)
        print(f"Executed {name}: {len(result_df)} rows -> {out_csv}")


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        load_database(conn)
        execute_queries(conn)


if __name__ == "__main__":
    main()
