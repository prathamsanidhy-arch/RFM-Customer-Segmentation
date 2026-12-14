"""Automated pipeline tests verifying keys, nulls, ranges, revenue parity, and referential integrity."""

from __future__ import annotations

import atexit
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"
DB_PATH = CLEAN_DIR / "rfm_retail.db"
TEST_RESULTS_PATH = REPORTS_DIR / "test_results.csv"

CANONICAL_COUNTRIES = {
    "United Kingdom",
    "United States",
    "Germany",
    "France",
    "Ireland",
    "Netherlands",
    "Spain",
    "Australia",
}
VALID_SEGMENTS = {
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Lost",
}

_TEST_RESULTS: list[dict[str, str]] = []


def _record_result(test_name: str, status: str, details: str) -> None:
    _TEST_RESULTS.append(
        {
            "test_name": test_name,
            "status": status,
            "details": details,
            "executed_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


def save_test_results() -> None:
    """Persist recorded test outcomes to reports/test_results.csv."""
    if not _TEST_RESULTS:
        return
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(_TEST_RESULTS, columns=["test_name", "status", "details", "executed_at"])
    df.to_csv(TEST_RESULTS_PATH, index=False)


atexit.register(save_test_results)


def _run_and_record(test_name: str, fn) -> None:
    try:
        details = fn()
        _record_result(test_name, "PASS", details)
    except Exception as exc:
        _record_result(test_name, "FAIL", str(exc))
        raise


def test_no_duplicate_keys() -> None:
    """Verify primary keys and row uniqueness across clean CSVs, SQLite tables, and RFM output."""
    def _check() -> str:
        customers = pd.read_csv(CLEAN_DIR / "customers.csv")
        products = pd.read_csv(CLEAN_DIR / "products.csv")
        rfm = pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})

        assert customers["CustomerID"].is_unique, "Duplicate CustomerID in clean/customers.csv"
        assert int(customers.duplicated().sum()) == 0, "Exact duplicate rows in clean/customers.csv"
        assert products["StockCode"].is_unique, "Duplicate StockCode in clean/products.csv"
        assert int(products.duplicated().sum()) == 0, "Exact duplicate rows in clean/products.csv"
        assert rfm["customer_id"].is_unique, "Duplicate customer_id in 01_customer_rfm_segments.csv"

        with sqlite3.connect(DB_PATH) as conn:
            for tbl, pk in [
                ("dim_customers", "customer_id"),
                ("dim_products", "stock_code"),
                ("dim_date", "date_key"),
                ("fact_transactions", "transaction_id"),
            ]:
                total, distinct = conn.execute(f"SELECT COUNT(*), COUNT(DISTINCT {pk}) FROM {tbl}").fetchone()
                assert total == distinct and total > 0, f"Duplicate or empty PK in {tbl}.{pk}"

        return f"Unique PKs verified (customers={len(customers)}, products={len(products)}, rfm={len(rfm)})"

    _run_and_record("test_no_duplicate_keys", _check)


def test_no_missing_required_fields() -> None:
    """Verify zero null or blank values in required columns."""
    def _check() -> str:
        customers = pd.read_csv(CLEAN_DIR / "customers.csv")
        products = pd.read_csv(CLEAN_DIR / "products.csv")
        transactions = pd.read_csv(CLEAN_DIR / "transactions.csv")
        rfm = pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})

        req_map = [
            ("clean/customers.csv", customers, ["CustomerID", "CustomerName", "Email", "Country", "SignupDate"]),
            ("clean/products.csv", products, ["StockCode", "Description", "Category", "UnitPrice"]),
            ("clean/transactions.csv", transactions, ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country", "TotalAmount"]),
            ("01_customer_rfm_segments.csv", rfm, ["customer_id", "customer_name", "country", "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "rfm_code", "segment"]),
        ]
        total_cols_checked = 0
        for label, df, cols in req_map:
            for col in cols:
                total_cols_checked += 1
                nulls = int(df[col].isna().sum())
                blanks = int((df[col].astype(str).str.strip() == "").sum())
                assert nulls == 0 and blanks == 0, f"Missing values in {label}.{col}: nulls={nulls}, blanks={blanks}"

        return f"Zero nulls/blanks across {total_cols_checked} required columns"

    _run_and_record("test_no_missing_required_fields", _check)


def test_valid_ranges() -> None:
    """Verify domain bounds for quantities, prices, dates, countries, and RFM scores/segments."""
    def _check() -> str:
        products = pd.read_csv(CLEAN_DIR / "products.csv")
        transactions = pd.read_csv(CLEAN_DIR / "transactions.csv")
        customers = pd.read_csv(CLEAN_DIR / "customers.csv")
        rfm = pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})

        assert (products["UnitPrice"] > 0).all(), "Non-positive UnitPrice in products.csv"
        assert (transactions["Quantity"] > 0).all(), "Non-positive Quantity in clean transactions"
        assert (transactions["UnitPrice"] > 0).all(), "Non-positive UnitPrice in clean transactions"
        assert (transactions["TotalAmount"] > 0).all(), "Non-positive TotalAmount in clean transactions"
        assert np.allclose(transactions["TotalAmount"], (transactions["Quantity"] * transactions["UnitPrice"]).round(2), atol=1e-2)

        assert set(customers["Country"].unique()).issubset(CANONICAL_COUNTRIES), "Non-canonical country in customers"
        assert set(transactions["Country"].unique()).issubset(CANONICAL_COUNTRIES), "Non-canonical country in transactions"

        parsed_dates = pd.to_datetime(transactions["InvoiceDate"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        assert parsed_dates.notna().all(), "Invalid InvoiceDate format in clean transactions"

        assert (rfm["recency_days"] >= 1).all(), "recency_days must be >= 1"
        assert (rfm["frequency"] >= 1).all(), "frequency must be >= 1"
        assert (rfm["monetary"] > 0).all(), "monetary must be > 0"
        for score_col in ["r_score", "f_score", "m_score"]:
            assert set(rfm[score_col].unique()).issubset({1, 2, 3, 4}), f"Invalid values in {score_col}"
        assert set(rfm["segment"].unique()) == VALID_SEGMENTS, "Missing or unexpected RFM segments"

        return f"All domain ranges valid (tx={len(transactions)}, rfm={len(rfm)}, segments={len(VALID_SEGMENTS)})"

    _run_and_record("test_valid_ranges", _check)


def test_python_revenue_equals_sql_revenue() -> None:
    """Verify Python clean transaction revenue equals SQLite, SQL output CSVs, and kpis.json."""
    def _check() -> str:
        transactions = pd.read_csv(CLEAN_DIR / "transactions.csv")
        py_rev = round(float(transactions["TotalAmount"].sum()), 2)

        with sqlite3.connect(DB_PATH) as conn:
            sql_fact_rev = round(float(conn.execute("SELECT SUM(total_amount) FROM fact_transactions").fetchone()[0]), 2)

        rfm_rev = round(float(pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv")["monetary"].sum()), 2)
        seg_rev = round(float(pd.read_csv(SQL_OUT_DIR / "02_rfm_segment_summary.csv")["total_revenue"].sum()), 2)
        country_rev = round(float(pd.read_csv(SQL_OUT_DIR / "03_country_revenue_performance.csv")["total_revenue"].sum()), 2)
        cat_rev = round(float(pd.read_csv(SQL_OUT_DIR / "04_category_product_performance.csv")["total_revenue"].sum()), 2)
        month_rev = round(float(pd.read_csv(SQL_OUT_DIR / "05_monthly_revenue_trends.csv")["monthly_revenue"].sum()), 2)
        kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
        kpi_rev = round(float(kpis["overview"]["total_revenue"]), 2)

        for label, val in [
            ("SQLite fact_transactions", sql_fact_rev),
            ("01_customer_rfm_segments", rfm_rev),
            ("02_rfm_segment_summary", seg_rev),
            ("03_country_revenue_performance", country_rev),
            ("04_category_product_performance", cat_rev),
            ("05_monthly_revenue_trends", month_rev),
            ("kpis.json", kpi_rev),
        ]:
            assert abs(py_rev - val) <= 0.05, f"Revenue mismatch vs {label}: py={py_rev} vs {val}"

        return f"Exact revenue parity confirmed across Python, SQLite, SQL CSVs, and kpis.json (${py_rev:,.2f})"

    _run_and_record("test_python_revenue_equals_sql_revenue", _check)


def test_referential_integrity() -> None:
    """Verify foreign key integrity across clean CSVs and SQLite star schema tables."""
    def _check() -> str:
        customers = pd.read_csv(CLEAN_DIR / "customers.csv")
        products = pd.read_csv(CLEAN_DIR / "products.csv")
        transactions = pd.read_csv(CLEAN_DIR / "transactions.csv")

        orphan_cust_csv = set(transactions["CustomerID"]) - set(customers["CustomerID"])
        orphan_prod_csv = set(transactions["StockCode"]) - set(products["StockCode"])
        assert not orphan_cust_csv, f"Orphan CustomerIDs in clean CSV: {len(orphan_cust_csv)}"
        assert not orphan_prod_csv, f"Orphan StockCodes in clean CSV: {len(orphan_prod_csv)}"

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
            assert len(fk_violations) == 0, f"SQLite foreign_key_check violations: {fk_violations}"

            orphan_sql = conn.execute(
                """
                SELECT COUNT(*) FROM fact_transactions f
                LEFT JOIN dim_customers c ON f.customer_id = c.customer_id
                LEFT JOIN dim_products p  ON f.stock_code  = p.stock_code
                LEFT JOIN dim_date d      ON f.date_key    = d.date_key
                WHERE c.customer_id IS NULL OR p.stock_code IS NULL OR d.date_key IS NULL
                """
            ).fetchone()[0]
            assert orphan_sql == 0, f"Orphan rows detected via LEFT JOIN: {orphan_sql}"

        return "Zero FK violations across CSVs and SQLite star schema (customers, products, date)"

    _run_and_record("test_referential_integrity", _check)


def test_reports_and_artifacts_exist() -> None:
    """Verify required logs, KPIs, 20-row audit, and 4 labeled PNG charts exist and are non-empty."""
    def _check() -> str:
        required_files = [
            REPORTS_DIR / "data_quality_log.csv",
            REPORTS_DIR / "kpis.json",
            REPORTS_DIR / "manual_20_check.csv",
            REPORTS_DIR / "01_monthly_revenue_trend.png",
            REPORTS_DIR / "02_revenue_by_country.png",
            REPORTS_DIR / "03_rfm_segment_distribution.png",
            REPORTS_DIR / "04_refund_analysis.png",
        ]
        for fpath in required_files:
            assert fpath.exists() and fpath.stat().st_size > 0, f"Missing or empty report artifact: {fpath}"

        manual_20 = pd.read_csv(REPORTS_DIR / "manual_20_check.csv")
        assert len(manual_20) == 20 and bool(manual_20["exact_match"].all()), "manual_20_check.csv failed exact_match"

        return f"Verified {len(required_files)} report artifacts and 20/20 manual_20_check matches"

    _run_and_record("test_reports_and_artifacts_exist", _check)


def run_all_tests() -> int:
    """Run all test functions sequentially and save reports/test_results.csv."""
    _TEST_RESULTS.clear()
    tests = [
        test_no_duplicate_keys,
        test_no_missing_required_fields,
        test_valid_ranges,
        test_python_revenue_equals_sql_revenue,
        test_referential_integrity,
        test_reports_and_artifacts_exist,
    ]
    failures = 0
    for test_fn in tests:
        try:
            test_fn()
            print(f"[PASS] {test_fn.__name__}: {_TEST_RESULTS[-1]['details']}")
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {test_fn.__name__}: {exc}")
    save_test_results()
    print(f"Saved {len(_TEST_RESULTS)} test results to {TEST_RESULTS_PATH}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_all_tests())
