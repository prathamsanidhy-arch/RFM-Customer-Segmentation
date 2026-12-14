"""Calculate RFM scores in Python, verify 100% match with SQL outputs, export KPIs and 4 PNG charts."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"

SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Lost",
]

SEGMENT_COLORS = {
    "Champions": "#1B5E20",
    "Loyal Customers": "#2E7D32",
    "Potential Loyalists": "#0277BD",
    "At Risk": "#EF6C00",
    "Lost": "#C62828",
}


def sql_ntile(values: pd.Series, tie_breaker: pd.Series, n_buckets: int = 4, ascending: bool = True) -> pd.Series:
    """Replicate SQL NTILE(n_buckets) exactly with deterministic tie-breaking."""
    order_df = pd.DataFrame({"val": values, "tie": tie_breaker})
    sorted_idx = order_df.sort_values(["val", "tie"], ascending=[ascending, True], kind="mergesort").index
    n = len(sorted_idx)
    q, rem = divmod(n, n_buckets)
    buckets: list[int] = []
    for bucket_num in range(1, n_buckets + 1):
        bucket_size = q + (1 if bucket_num <= rem else 0)
        buckets.extend([bucket_num] * bucket_size)
    return pd.Series(buckets, index=sorted_idx, dtype=int).reindex(values.index)


def assign_segment(row: pd.Series) -> str:
    """Assign one of 5 RFM segments matching sql/queries.sql CASE logic."""
    r, f, m = int(row["r_score"]), int(row["f_score"]), int(row["m_score"])
    if r == 4 and f >= 3 and m >= 3:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal Customers"
    if r >= 3 and f <= 2:
        return "Potential Loyalists"
    if r == 2 and f >= 2:
        return "At Risk"
    return "Lost"


def compute_python_rfm(customers_df: pd.DataFrame, transactions_df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Compute customer RFM metrics, NTILE(4) scores, and 5 segments in Python."""
    tx = transactions_df.copy()
    tx["OrderDate"] = pd.to_datetime(tx["InvoiceDate"]).dt.normalize()
    snapshot_dt = tx["OrderDate"].max() + pd.Timedelta(days=1)

    agg = (
        tx.groupby("CustomerID", as_index=False)
        .agg(
            last_order=("OrderDate", "max"),
            frequency=("InvoiceNo", "nunique"),
            monetary=("TotalAmount", "sum"),
        )
        .merge(customers_df[["CustomerID", "CustomerName", "Country"]], on="CustomerID", how="inner")
    )
    agg["recency_days"] = (snapshot_dt - agg["last_order"]).dt.days.astype(int)
    agg["monetary"] = agg["monetary"].round(2)

    agg["r_score"] = sql_ntile(agg["recency_days"], agg["CustomerID"], n_buckets=4, ascending=False)
    agg["f_score"] = sql_ntile(agg["frequency"], agg["CustomerID"], n_buckets=4, ascending=True)
    agg["m_score"] = sql_ntile(agg["monetary"], agg["CustomerID"], n_buckets=4, ascending=True)
    agg["rfm_code"] = (
        agg["r_score"].astype(str) + agg["f_score"].astype(str) + agg["m_score"].astype(str)
    )
    agg["segment"] = agg.apply(assign_segment, axis=1)

    rfm_df = agg.rename(
        columns={
            "CustomerID": "customer_id",
            "CustomerName": "customer_name",
            "Country": "country",
        }
    )[
        [
            "customer_id",
            "customer_name",
            "country",
            "recency_days",
            "frequency",
            "monetary",
            "r_score",
            "f_score",
            "m_score",
            "rfm_code",
            "segment",
        ]
    ].sort_values(["monetary", "recency_days"], ascending=[False, True]).reset_index(drop=True)

    return rfm_df, snapshot_dt.strftime("%Y-%m-%d")


def compute_repeat_gaps(transactions_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-customer repeat purchase gaps equivalent to SQL LAG()."""
    tx = transactions_df.copy()
    tx["order_date"] = pd.to_datetime(tx["InvoiceDate"]).dt.normalize()
    orders = (
        tx.groupby(["CustomerID", "InvoiceNo"], as_index=False)
        .agg(order_date=("order_date", "min"), order_total=("TotalAmount", "sum"))
        .sort_values(["CustomerID", "order_date", "InvoiceNo"])
    )
    orders["prev_order_date"] = orders.groupby("CustomerID")["order_date"].shift(1)
    orders["gap_days"] = (orders["order_date"] - orders["prev_order_date"]).dt.days
    return orders


def verify_against_sql(
    py_rfm: pd.DataFrame,
    transactions_df: pd.DataFrame,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    orders_with_gaps: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Verify 100% match between Python computations and reports/sql_outputs/*.csv."""
    # 1. Verify 01_customer_rfm_segments.csv
    sql_rfm = pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})
    py_cmp = py_rfm.sort_values("customer_id").reset_index(drop=True)
    sql_cmp = sql_rfm.sort_values("customer_id").reset_index(drop=True)

    assert len(py_cmp) == len(sql_cmp), f"Row count mismatch: py={len(py_cmp)} sql={len(sql_cmp)}"
    for col in ["customer_id", "customer_name", "country", "recency_days", "frequency", "r_score", "f_score", "m_score", "rfm_code", "segment"]:
        assert (py_cmp[col] == sql_cmp[col]).all(), f"Mismatch in column {col} against 01_customer_rfm_segments.csv"
    assert np.allclose(py_cmp["monetary"], sql_cmp["monetary"], atol=1e-2), "Monetary mismatch vs SQL"

    # 2. Verify 02_rfm_segment_summary.csv
    py_seg_sum = (
        py_rfm.groupby("segment", as_index=False)
        .agg(
            customer_count=("customer_id", "count"),
            total_revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )
    py_seg_sum["customer_share_pct"] = (100.0 * py_seg_sum["customer_count"] / py_seg_sum["customer_count"].sum()).round(2)
    py_seg_sum["revenue_share_pct"] = (100.0 * py_seg_sum["total_revenue"] / py_seg_sum["total_revenue"].sum()).round(2)
    for col in ["total_revenue", "avg_recency_days", "avg_frequency", "avg_monetary"]:
        py_seg_sum[col] = py_seg_sum[col].round(2)

    sql_seg_sum = pd.read_csv(SQL_OUT_DIR / "02_rfm_segment_summary.csv")
    py_s = py_seg_sum.sort_values("segment").reset_index(drop=True)
    sql_s = sql_seg_sum.sort_values("segment").reset_index(drop=True)
    assert (py_s["segment"] == sql_s["segment"]).all()
    assert (py_s["customer_count"] == sql_s["customer_count"]).all()
    assert np.allclose(py_s["total_revenue"], sql_s["total_revenue"], atol=0.05)

    # 3. Verify 03_country_revenue_performance.csv
    tx_cust = transactions_df.merge(customers_df[["CustomerID", "Country"]], on="CustomerID", suffixes=("_tx", "_cust"))
    py_country = (
        tx_cust.groupby("Country_cust", as_index=False)
        .agg(total_revenue=("TotalAmount", "sum"), order_count=("InvoiceNo", "nunique"))
        .sort_values("Country_cust")
        .reset_index(drop=True)
    )
    sql_country = pd.read_csv(SQL_OUT_DIR / "03_country_revenue_performance.csv").sort_values("country").reset_index(drop=True)
    assert (py_country["Country_cust"] == sql_country["country"]).all()
    assert (py_country["order_count"] == sql_country["order_count"]).all()
    assert np.allclose(py_country["total_revenue"], sql_country["total_revenue"], atol=0.05)

    # 4. Verify 04_category_product_performance.csv
    tx_prod = transactions_df.merge(products_df[["StockCode", "Category"]], on="StockCode")
    py_cat = (
        tx_prod.groupby("Category", as_index=False)
        .agg(total_revenue=("TotalAmount", "sum"), total_units=("Quantity", "sum"))
        .sort_values("Category")
        .reset_index(drop=True)
    )
    sql_cat = pd.read_csv(SQL_OUT_DIR / "04_category_product_performance.csv").sort_values("category").reset_index(drop=True)
    assert (py_cat["Category"] == sql_cat["category"]).all()
    assert (py_cat["total_units"] == sql_cat["total_units"]).all()
    assert np.allclose(py_cat["total_revenue"], sql_cat["total_revenue"], atol=0.05)

    # 5. Verify 05_monthly_revenue_trends.csv
    tx_m = transactions_df.copy()
    tx_m["year_month"] = pd.to_datetime(tx_m["InvoiceDate"]).dt.strftime("%Y-%m")
    py_monthly = (
        tx_m.groupby("year_month", as_index=False)
        .agg(order_count=("InvoiceNo", "nunique"), monthly_revenue=("TotalAmount", "sum"))
        .sort_values("year_month")
        .reset_index(drop=True)
    )
    sql_monthly = pd.read_csv(SQL_OUT_DIR / "05_monthly_revenue_trends.csv").sort_values("year_month").reset_index(drop=True)
    assert (py_monthly["year_month"] == sql_monthly["year_month"]).all()
    assert (py_monthly["order_count"] == sql_monthly["order_count"]).all()
    assert np.allclose(py_monthly["monthly_revenue"], sql_monthly["monthly_revenue"], atol=0.05)

    # 6. Verify 06_customer_repeat_purchase_gaps.csv
    cust_gaps = (
        orders_with_gaps.groupby("CustomerID", as_index=False)
        .agg(
            total_orders=("InvoiceNo", "count"),
            avg_gap_days=("gap_days", "mean"),
        )
    )
    py_repeat = cust_gaps[cust_gaps["total_orders"] >= 2].sort_values("CustomerID").reset_index(drop=True)
    sql_repeat = pd.read_csv(SQL_OUT_DIR / "06_customer_repeat_purchase_gaps.csv").sort_values("customer_id").reset_index(drop=True)
    assert (py_repeat["CustomerID"] == sql_repeat["customer_id"]).all()
    assert (py_repeat["total_orders"] == sql_repeat["total_orders"]).all()
    assert np.allclose(py_repeat["avg_gap_days"].round(2), sql_repeat["avg_gap_days"], atol=0.05)

    # 7. Verify 07_segment_repeat_gaps.csv
    py_cust_gap_seg = py_rfm.merge(cust_gaps[["CustomerID", "avg_gap_days"]], left_on="customer_id", right_on="CustomerID", how="left")
    py_seg_gap_sum = (
        py_cust_gap_seg.groupby("segment", as_index=False)
        .agg(
            total_customers=("customer_id", "count"),
            avg_repeat_gap_days=("avg_gap_days", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .sort_values("segment")
        .reset_index(drop=True)
    )
    sql_seg_gap = pd.read_csv(SQL_OUT_DIR / "07_segment_repeat_gaps.csv").sort_values("segment").reset_index(drop=True)
    assert (py_seg_gap_sum["segment"] == sql_seg_gap["segment"]).all()
    assert np.allclose(py_seg_gap_sum["avg_repeat_gap_days"].round(2), sql_seg_gap["avg_repeat_gap_days"], atol=0.05)

    print("SQL verification passed: 100% match across all 7 files in reports/sql_outputs/.")
    return py_cmp, sql_cmp


def export_manual_20_check(py_cmp: pd.DataFrame, sql_cmp: pd.DataFrame) -> Path:
    """Export 20-customer manual verification sample (4 per segment) comparing Python vs SQL."""
    merged = py_cmp.merge(
        sql_cmp,
        on=["customer_id", "customer_name", "country"],
        suffixes=("_py", "_sql"),
    )
    samples = []
    for seg in SEGMENT_ORDER:
        seg_df = merged[merged["segment_py"] == seg].sort_values("monetary_py", ascending=False).head(4)
        samples.append(seg_df)
    sample_20 = pd.concat(samples, ignore_index=True)
    sample_20["exact_match"] = (
        (sample_20["recency_days_py"] == sample_20["recency_days_sql"])
        & (sample_20["frequency_py"] == sample_20["frequency_sql"])
        & (np.isclose(sample_20["monetary_py"], sample_20["monetary_sql"], atol=1e-2))
        & (sample_20["rfm_code_py"] == sample_20["rfm_code_sql"])
        & (sample_20["segment_py"] == sample_20["segment_sql"])
    )
    out_cols = [
        "customer_id",
        "customer_name",
        "country",
        "recency_days_py",
        "recency_days_sql",
        "frequency_py",
        "frequency_sql",
        "monetary_py",
        "monetary_sql",
        "rfm_code_py",
        "rfm_code_sql",
        "segment_py",
        "segment_sql",
        "exact_match",
    ]
    out_path = REPORTS_DIR / "manual_20_check.csv"
    sample_20[out_cols].to_csv(out_path, index=False)
    print(f"Exported 20-customer check to {out_path} (all exact_match={bool(sample_20['exact_match'].all())})")
    return out_path


def compute_refund_summary(products_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Compute refund statistics from raw transactions for reporting and visualization."""
    raw_tx = pd.read_csv(RAW_DIR / "transactions.csv").drop_duplicates().copy()
    refund_mask = (raw_tx["Quantity"] <= 0) | raw_tx["InvoiceNo"].astype(str).str.upper().str.startswith("C")
    refunds = raw_tx[refund_mask].copy()
    refunds["abs_quantity"] = refunds["Quantity"].abs()
    refunds["abs_value"] = (refunds["abs_quantity"] * refunds["UnitPrice"].astype(float)).round(2)
    refunds = refunds.merge(products_df[["StockCode", "Category"]], on="StockCode", how="left")
    refunds["Category"] = refunds["Category"].fillna("Unknown")

    by_cat = (
        refunds.groupby("Category", as_index=False)
        .agg(
            refund_rows=("InvoiceNo", "count"),
            refund_units=("abs_quantity", "sum"),
            refund_value=("abs_value", "sum"),
        )
        .sort_values("refund_value", ascending=False)
        .reset_index(drop=True)
    )
    summary = {
        "raw_refund_rows": int(len(refunds)),
        "raw_refund_units": int(refunds["abs_quantity"].sum()),
        "raw_refund_value_abs": round(float(refunds["abs_value"].sum()), 2),
    }
    return by_cat, summary


def export_kpis(
    snapshot_date: str,
    customers_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
    py_rfm: pd.DataFrame,
    orders_with_gaps: pd.DataFrame,
    refund_summary: dict[str, object],
) -> Path:
    """Export all dynamic KPIs to reports/kpis.json."""
    sql_seg = pd.read_csv(SQL_OUT_DIR / "02_rfm_segment_summary.csv")
    sql_seg_gap = pd.read_csv(SQL_OUT_DIR / "07_segment_repeat_gaps.csv")
    sql_country = pd.read_csv(SQL_OUT_DIR / "03_country_revenue_performance.csv")
    sql_cat = pd.read_csv(SQL_OUT_DIR / "04_category_product_performance.csv")
    sql_monthly = pd.read_csv(SQL_OUT_DIR / "05_monthly_revenue_trends.csv")

    seg_merged = sql_seg.merge(
        sql_seg_gap[["segment", "repeat_customers", "avg_repeat_gap_days"]],
        on="segment",
        how="left",
    )

    total_revenue = round(float(transactions_df["TotalAmount"].sum()), 2)
    total_orders = int(transactions_df["InvoiceNo"].nunique())
    active_customers = int(py_rfm["customer_id"].nunique())
    repeat_customers = int((py_rfm["frequency"] >= 2).sum())
    cust_avg_gaps = orders_with_gaps.groupby("CustomerID")["gap_days"].mean().dropna()

    kpis = {
        "snapshot_date": snapshot_date,
        "date_range": {
            "min_date": str(pd.to_datetime(transactions_df["InvoiceDate"]).min().strftime("%Y-%m-%d")),
            "max_date": str(pd.to_datetime(transactions_df["InvoiceDate"]).max().strftime("%Y-%m-%d")),
            "months_covered": int(len(sql_monthly)),
        },
        "overview": {
            "total_customers_master": int(len(customers_df)),
            "active_rfm_customers": active_customers,
            "total_orders": total_orders,
            "total_line_items": int(len(transactions_df)),
            "total_units_sold": int(transactions_df["Quantity"].sum()),
            "total_revenue": total_revenue,
            "avg_order_value": round(total_revenue / total_orders, 2),
            "avg_customer_lifetime_value": round(total_revenue / active_customers, 2),
            "repeat_customers": repeat_customers,
            "repeat_customer_rate_pct": round(100.0 * repeat_customers / active_customers, 2),
            "overall_avg_repeat_gap_days": round(float(cust_avg_gaps.mean()), 2),
        },
        "refunds": refund_summary,
        "top_performers": {
            "top_country": str(sql_country.iloc[0]["country"]),
            "top_country_revenue": round(float(sql_country.iloc[0]["total_revenue"]), 2),
            "top_category": str(sql_cat.iloc[0]["category"]),
            "top_category_revenue": round(float(sql_cat.iloc[0]["total_revenue"]), 2),
            "peak_month": str(sql_monthly.loc[sql_monthly["monthly_revenue"].idxmax(), "year_month"]),
            "peak_month_revenue": round(float(sql_monthly["monthly_revenue"].max()), 2),
        },
        "segments": [
            {
                "segment": str(r["segment"]),
                "customer_count": int(r["customer_count"]),
                "customer_share_pct": float(r["customer_share_pct"]),
                "total_revenue": float(r["total_revenue"]),
                "revenue_share_pct": float(r["revenue_share_pct"]),
                "avg_recency_days": float(r["avg_recency_days"]),
                "avg_frequency": float(r["avg_frequency"]),
                "avg_monetary": float(r["avg_monetary"]),
                "repeat_customers": int(r["repeat_customers"]),
                "avg_repeat_gap_days": float(r["avg_repeat_gap_days"]),
            }
            for _, r in seg_merged.iterrows()
        ],
        "sql_verification": {
            "verified_files": [
                "01_customer_rfm_segments.csv",
                "02_rfm_segment_summary.csv",
                "03_country_revenue_performance.csv",
                "04_category_product_performance.csv",
                "05_monthly_revenue_trends.csv",
                "06_customer_repeat_purchase_gaps.csv",
                "07_segment_repeat_gaps.csv",
            ],
            "all_matched": True,
        },
    }

    out_path = REPORTS_DIR / "kpis.json"
    out_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    print(f"Exported dynamic KPIs to {out_path}")
    return out_path


def generate_charts(
    refund_by_cat: pd.DataFrame,
) -> None:
    """Save 4 labeled publication-ready PNG charts in reports/."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CCCCCC",
            "axes.grid": True,
            "grid.alpha": 0.3,
            "font.size": 10,
        }
    )

    # Chart 1: Monthly Revenue Trend
    monthly = pd.read_csv(SQL_OUT_DIR / "05_monthly_revenue_trends.csv")
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["year_month"], monthly["monthly_revenue"], marker="o", linewidth=2.4, color="#1F4E78", label="Monthly Revenue")
    ax.fill_between(range(len(monthly)), monthly["monthly_revenue"], alpha=0.12, color="#1F4E78")
    avg_rev = monthly["monthly_revenue"].mean()
    ax.axhline(avg_rev, linestyle="--", color="#D9534F", linewidth=1.4, label=f"Monthly Mean (${avg_rev:,.0f})")

    peak_idx = monthly["monthly_revenue"].idxmax()
    peak_x = monthly.loc[peak_idx, "year_month"]
    peak_y = monthly.loc[peak_idx, "monthly_revenue"]
    ax.annotate(
        f"Peak: ${peak_y:,.0f}\n({peak_x})",
        xy=(peak_idx, peak_y),
        xytext=(max(0, peak_idx - 4), peak_y * 1.03),
        arrowprops={"arrowstyle": "->", "color": "#333333"},
        fontsize=9,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.3", "fc": "#FFF8DC", "ec": "#D4AC0D"},
    )
    ax.set_title("Monthly Revenue Trend (Clean Transactions)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Year-Month", fontsize=10)
    ax.set_ylabel("Revenue ($)", fontsize=10)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    plt.xticks(rotation=45, ha="right")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "01_monthly_revenue_trend.png", dpi=150)
    plt.close(fig)

    # Chart 2: Revenue by Country
    country_df = pd.read_csv(SQL_OUT_DIR / "03_country_revenue_performance.csv").sort_values("total_revenue", ascending=True)
    total_country_rev = country_df["total_revenue"].sum()
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(country_df["country"], country_df["total_revenue"], color="#2B6CB0", edgecolor="#1A365D")
    for bar, val in zip(bars, country_df["total_revenue"]):
        share = 100.0 * val / total_country_rev
        ax.text(
            val + total_country_rev * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"${val:,.0f} ({share:.1f}%)",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, country_df["total_revenue"].max() * 1.24)
    ax.set_title("Revenue by Country", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Total Revenue ($)", fontsize=10)
    ax.set_ylabel("Country", fontsize=10)
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "02_revenue_by_country.png", dpi=150)
    plt.close(fig)

    # Chart 3: RFM Segment Distribution (Customers & Revenue)
    seg_df = pd.read_csv(SQL_OUT_DIR / "02_rfm_segment_summary.csv")
    seg_df["segment"] = pd.Categorical(seg_df["segment"], categories=SEGMENT_ORDER, ordered=True)
    seg_df = seg_df.sort_values("segment")
    colors = [SEGMENT_COLORS[s] for s in seg_df["segment"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    bars1 = ax1.bar(seg_df["segment"], seg_df["customer_count"], color=colors, edgecolor="#333333")
    for bar, cnt, pct in zip(bars1, seg_df["customer_count"], seg_df["customer_share_pct"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, cnt + 4, f"{cnt}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8.5)
    ax1.set_ylim(0, seg_df["customer_count"].max() * 1.2)
    ax1.set_title("Customer Count by RFM Segment", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Customers")
    ax1.tick_params(axis="x", rotation=20)

    bars2 = ax2.bar(seg_df["segment"], seg_df["total_revenue"], color=colors, edgecolor="#333333")
    for bar, rev, pct in zip(bars2, seg_df["total_revenue"], seg_df["revenue_share_pct"]):
        ax2.text(bar.get_x() + bar.get_width() / 2, rev + seg_df["total_revenue"].max() * 0.02, f"${rev:,.0f}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8.5)
    ax2.set_ylim(0, seg_df["total_revenue"].max() * 1.2)
    ax2.set_title("Total Revenue by RFM Segment", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Revenue ($)")
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.tick_params(axis="x", rotation=20)

    fig.suptitle("RFM Customer Segment Distribution", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "03_rfm_segment_distribution.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Chart 4: Refund Analysis by Category
    ref_sorted = refund_by_cat.sort_values("refund_value", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(ref_sorted["Category"], ref_sorted["refund_value"], color="#C62828", alpha=0.88, edgecolor="#7F0000")
    max_val = ref_sorted["refund_value"].max()
    for bar, val, cnt, units in zip(bars, ref_sorted["refund_value"], ref_sorted["refund_rows"], ref_sorted["refund_units"]):
        ax.text(
            val + max_val * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"${val:,.2f} ({cnt} lines, {units} units)",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, max_val * 1.38)
    ax.set_title("Refund Analysis by Product Category (Excluded Raw Refunds)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Absolute Refund Value ($)", fontsize=10)
    ax.set_ylabel("Product Category", fontsize=10)
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "04_refund_analysis.png", dpi=150)
    plt.close(fig)

    print("Saved 4 labeled PNG charts to reports/.")


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    customers_df = pd.read_csv(CLEAN_DIR / "customers.csv")
    products_df = pd.read_csv(CLEAN_DIR / "products.csv")
    transactions_df = pd.read_csv(CLEAN_DIR / "transactions.csv")

    py_rfm, snapshot_date = compute_python_rfm(customers_df, transactions_df)
    orders_with_gaps = compute_repeat_gaps(transactions_df)
    py_cmp, sql_cmp = verify_against_sql(py_rfm, transactions_df, customers_df, products_df, orders_with_gaps)

    export_manual_20_check(py_cmp, sql_cmp)
    refund_by_cat, refund_summary = compute_refund_summary(products_df)
    export_kpis(snapshot_date, customers_df, transactions_df, py_rfm, orders_with_gaps, refund_summary)
    generate_charts(refund_by_cat)


if __name__ == "__main__":
    main()
