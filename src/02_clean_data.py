"""Clean raw Online Retail CSVs into data/clean/ and log quality checks."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"

COUNTRY_STANDARDIZATION: dict[str, str] = {
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "united kingdom": "United Kingdom",
    "usa": "United States",
    "u.s.a.": "United States",
    "united states": "United States",
    "de": "Germany",
    "germany": "Germany",
    "france": "France",
    "eire": "Ireland",
    "ireland": "Ireland",
    "nl": "Netherlands",
    "netherlands": "Netherlands",
    "spain": "Spain",
    "au": "Australia",
    "australia": "Australia",
}

DATE_FORMATS = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%m-%d-%Y",
]


def standardize_country(series: pd.Series) -> tuple[pd.Series, int]:
    """Map country variants to canonical names and return cleaned series + modified row count."""
    cleaned = series.astype(str).str.strip()
    mapped = cleaned.str.lower().map(COUNTRY_STANDARDIZATION).fillna(cleaned)
    changed_count = int((mapped != series.astype(str)).sum())
    return mapped, changed_count


def parse_mixed_dates(series: pd.Series, primary_format: str = "%Y-%m-%d %H:%M:%S") -> tuple[pd.Series, int, int]:
    """Parse mixed date strings; return parsed timestamps, standardized count, and invalid count."""
    raw_str = series.astype(str).str.strip()
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    primary_mask = pd.Series(False, index=series.index)
    formats_ordered = [primary_format] + [f for f in DATE_FORMATS if f != primary_format]
    for i, fmt in enumerate(formats_ordered):
        unparsed_mask = parsed.isna()
        if not unparsed_mask.any():
            break
        attempt = pd.to_datetime(raw_str[unparsed_mask], format=fmt, errors="coerce")
        valid_now = attempt.notna()
        if i == 0:
            primary_mask.loc[attempt.index[valid_now]] = True
        parsed.loc[attempt.index[valid_now]] = attempt[valid_now]

    valid_total = int(parsed.notna().sum())
    standardized_count = int(valid_total - int(primary_mask.sum()))
    invalid_count = int(parsed.isna().sum())
    return parsed, standardized_count, invalid_count


def clean_customers(log_rows: list[dict[str, object]]) -> pd.DataFrame:
    """Clean customers.csv and record quality actions."""
    df = pd.read_csv(RAW_DIR / "customers.csv")

    before_dups = len(df)
    df = df.drop_duplicates().drop_duplicates(subset=["CustomerID"], keep="first").copy()
    dup_removed = before_dups - len(df)
    log_rows.append(
        {
            "issue": "customers.csv: Duplicate customer rows",
            "rule_applied": "Drop exact duplicates and duplicate CustomerID keeping first",
            "rows_affected": dup_removed,
        }
    )

    df["Country"], country_changed = standardize_country(df["Country"])
    log_rows.append(
        {
            "issue": "customers.csv: Inconsistent country names",
            "rule_applied": "Normalize country aliases (UK/U.K., USA/U.S.A., DE, EIRE, etc.) to canonical names",
            "rows_affected": country_changed,
        }
    )

    parsed_dates, std_dates, bad_dates = parse_mixed_dates(df["SignupDate"], primary_format="%Y-%m-%d")
    if bad_dates > 0:
        df = df[parsed_dates.notna()].copy()
        parsed_dates = parsed_dates[parsed_dates.notna()]
    df["SignupDate"] = parsed_dates.dt.strftime("%Y-%m-%d")
    log_rows.append(
        {
            "issue": "customers.csv: Mixed signup date formats",
            "rule_applied": "Standardize non-ISO valid dates to YYYY-MM-DD",
            "rows_affected": std_dates,
        }
    )
    if bad_dates > 0:
        log_rows.append(
            {
                "issue": "customers.csv: Unparseable signup dates",
                "rule_applied": "Drop customer rows with invalid SignupDate",
                "rows_affected": bad_dates,
            }
        )

    return df.reset_index(drop=True)


def clean_products(log_rows: list[dict[str, object]]) -> pd.DataFrame:
    """Clean products.csv and record quality actions."""
    df = pd.read_csv(RAW_DIR / "products.csv")

    before_dups = len(df)
    df = df.drop_duplicates().drop_duplicates(subset=["StockCode"], keep="first").copy()
    dup_removed = before_dups - len(df)
    log_rows.append(
        {
            "issue": "products.csv: Duplicate product rows",
            "rule_applied": "Drop exact duplicates and duplicate StockCode keeping first",
            "rows_affected": dup_removed,
        }
    )

    before_valid = len(df)
    df = df[df["StockCode"].notna() & df["Description"].notna() & (df["UnitPrice"] > 0)].copy()
    invalid_prod = before_valid - len(df)
    if invalid_prod > 0:
        log_rows.append(
            {
                "issue": "products.csv: Invalid product attributes",
                "rule_applied": "Drop rows with missing StockCode/Description or UnitPrice <= 0",
                "rows_affected": invalid_prod,
            }
        )

    return df.reset_index(drop=True)


def clean_transactions(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    log_rows: list[dict[str, object]],
) -> pd.DataFrame:
    """Clean transactions.csv and record all quality actions."""
    df = pd.read_csv(RAW_DIR / "transactions.csv")

    # 1. Exact duplicate rows
    before_dups = len(df)
    df = df.drop_duplicates().copy()
    dup_removed = before_dups - len(df)
    log_rows.append(
        {
            "issue": "transactions.csv: Exact duplicate rows",
            "rule_applied": "Drop exact duplicate transaction line items",
            "rows_affected": dup_removed,
        }
    )

    # 2. Missing CustomerID
    missing_cid_mask = df["CustomerID"].isna() | (df["CustomerID"].astype(str).str.strip() == "")
    missing_cid_count = int(missing_cid_mask.sum())
    df = df[~missing_cid_mask].copy()
    log_rows.append(
        {
            "issue": "transactions.csv: Missing CustomerID",
            "rule_applied": "Drop transactions without a valid CustomerID",
            "rows_affected": missing_cid_count,
        }
    )

    # 3. Negative quantities / refund cancellations
    refund_mask = (df["Quantity"] <= 0) | df["InvoiceNo"].astype(str).str.upper().str.startswith("C")
    refund_count = int(refund_mask.sum())
    df = df[~refund_mask].copy()
    log_rows.append(
        {
            "issue": "transactions.csv: Negative quantities / refunds",
            "rule_applied": "Exclude rows with Quantity <= 0 or C-prefixed cancellation invoices",
            "rows_affected": refund_count,
        }
    )

    # 4. Non-positive UnitPrice
    bad_price_mask = df["UnitPrice"].isna() | (df["UnitPrice"] <= 0)
    bad_price_count = int(bad_price_mask.sum())
    if bad_price_count > 0:
        df = df[~bad_price_mask].copy()
        log_rows.append(
            {
                "issue": "transactions.csv: Non-positive UnitPrice",
                "rule_applied": "Drop rows with missing or UnitPrice <= 0",
                "rows_affected": bad_price_count,
            }
        )

    # 5. Date format standardization & invalid date removal
    parsed_dates, std_dates, bad_dates = parse_mixed_dates(df["InvoiceDate"])
    df = df[parsed_dates.notna()].copy()
    df["InvoiceDate"] = parsed_dates[parsed_dates.notna()].dt.strftime("%Y-%m-%d %H:%M:%S")
    log_rows.append(
        {
            "issue": "transactions.csv: Non-ISO valid date formats",
            "rule_applied": "Standardize DD/MM/YYYY, YYYY/MM/DD, and MM-DD-YYYY formats to YYYY-MM-DD HH:MM:SS",
            "rows_affected": std_dates,
        }
    )
    log_rows.append(
        {
            "issue": "transactions.csv: Unparseable bad InvoiceDate values",
            "rule_applied": "Drop rows where InvoiceDate cannot be parsed into a valid datetime",
            "rows_affected": bad_dates,
        }
    )

    # 6. Country standardization
    df["Country"], country_changed = standardize_country(df["Country"])
    log_rows.append(
        {
            "issue": "transactions.csv: Inconsistent country names",
            "rule_applied": "Normalize country aliases (UK/U.K., USA/U.S.A., DE, EIRE, etc.) to canonical names",
            "rows_affected": country_changed,
        }
    )

    # 7. Referential integrity check
    valid_cids = set(customers_df["CustomerID"])
    valid_skus = set(products_df["StockCode"])
    orphan_mask = (~df["CustomerID"].isin(valid_cids)) | (~df["StockCode"].isin(valid_skus))
    orphan_count = int(orphan_mask.sum())
    if orphan_count > 0:
        df = df[~orphan_mask].copy()
        log_rows.append(
            {
                "issue": "transactions.csv: Orphan CustomerID or StockCode",
                "rule_applied": "Drop transactions referencing missing customer or product master keys",
                "rows_affected": orphan_count,
            }
        )

    df["Quantity"] = df["Quantity"].astype(int)
    df["UnitPrice"] = df["UnitPrice"].astype(float).round(2)
    df["TotalAmount"] = (df["Quantity"] * df["UnitPrice"]).round(2)
    return df.sort_values(["InvoiceDate", "InvoiceNo", "StockCode"]).reset_index(drop=True)


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    log_rows: list[dict[str, object]] = []
    customers_clean = clean_customers(log_rows)
    products_clean = clean_products(log_rows)
    transactions_clean = clean_transactions(customers_clean, products_clean, log_rows)

    customers_clean.to_csv(CLEAN_DIR / "customers.csv", index=False)
    products_clean.to_csv(CLEAN_DIR / "products.csv", index=False)
    transactions_clean.to_csv(CLEAN_DIR / "transactions.csv", index=False)

    quality_df = pd.DataFrame(log_rows, columns=["issue", "rule_applied", "rows_affected"])
    quality_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print(f"Clean customers: {len(customers_clean)} rows")
    print(f"Clean products: {len(products_clean)} rows")
    print(f"Clean transactions: {len(transactions_clean)} rows")
    print(f"Saved data quality log to {REPORTS_DIR / 'data_quality_log.csv'}")


if __name__ == "__main__":
    main()
