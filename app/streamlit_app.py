"""Interactive Streamlit dashboard for Online Retail RFM Customer Segmentation."""

from __future__ import annotations

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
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

st.set_page_config(
    page_title="RFM Customer Segmentation Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data() -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load KPIs, RFM segments, clean transactions + products, and data quality log."""
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    rfm_df = pd.read_csv(SQL_OUT_DIR / "01_customer_rfm_segments.csv", dtype={"rfm_code": str})
    tx_df = pd.read_csv(CLEAN_DIR / "transactions.csv")
    prod_df = pd.read_csv(CLEAN_DIR / "products.csv")
    quality_df = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")

    tx_df["OrderDate"] = pd.to_datetime(tx_df["InvoiceDate"]).dt.date
    tx_df["YearMonth"] = pd.to_datetime(tx_df["InvoiceDate"]).dt.strftime("%Y-%m")
    tx_enriched = tx_df.merge(prod_df[["StockCode", "Category"]], on="StockCode", how="left").merge(
        rfm_df[["customer_id", "segment"]],
        left_on="CustomerID",
        right_on="customer_id",
        how="left",
    )
    return kpis, rfm_df, tx_enriched, quality_df


def main() -> None:
    kpis, rfm_df, tx_df, quality_df = load_data()

    st.title("Online Retail RFM Customer Segmentation")
    st.caption(
        f"Snapshot Date: {kpis['snapshot_date']} | "
        f"Data Window: {kpis['date_range']['min_date']} to {kpis['date_range']['max_date']} | "
        f"SQL Verification: {'Passed' if kpis['sql_verification']['all_matched'] else 'Check Needed'}"
    )

    # Sidebar Filters
    st.sidebar.header("Dashboard Filters")
    all_segments = [s for s in SEGMENT_ORDER if s in rfm_df["segment"].unique()]
    selected_segments = st.sidebar.multiselect(
        "RFM Segment",
        options=all_segments,
        default=all_segments,
    )

    all_countries = sorted(rfm_df["country"].dropna().unique().tolist())
    selected_countries = st.sidebar.multiselect(
        "Country",
        options=all_countries,
        default=all_countries,
    )

    all_categories = sorted(tx_df["Category"].dropna().unique().tolist())
    selected_categories = st.sidebar.multiselect(
        "Product Category",
        options=all_categories,
        default=all_categories,
    )

    min_date = tx_df["OrderDate"].min()
    max_date = tx_df["OrderDate"].max()
    date_range = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = min_date, max_date

    # Apply filters
    filtered_tx = tx_df[
        tx_df["segment"].isin(selected_segments)
        & tx_df["Country"].isin(selected_countries)
        & tx_df["Category"].isin(selected_categories)
        & (tx_df["OrderDate"] >= start_date)
        & (tx_df["OrderDate"] <= end_date)
    ]

    filtered_rfm = rfm_df[
        rfm_df["segment"].isin(selected_segments) & rfm_df["country"].isin(selected_countries)
    ]

    # 4 KPI Cards (baseline values sourced dynamically from reports/kpis.json)
    overview = kpis["overview"]
    filt_customers = int(filtered_tx["CustomerID"].nunique())
    filt_revenue = float(filtered_tx["TotalAmount"].sum())
    filt_orders = int(filtered_tx["InvoiceNo"].nunique())
    filt_aov = filt_revenue / filt_orders if filt_orders > 0 else 0.0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Active Customers",
        f"{filt_customers:,}",
        f"{(100.0 * filt_customers / overview['active_rfm_customers']):.1f}% of {overview['active_rfm_customers']:,}",
    )
    col2.metric(
        "Filtered Revenue",
        f"${filt_revenue:,.2f}",
        f"{(100.0 * filt_revenue / overview['total_revenue']):.1f}% of ${overview['total_revenue']:,.0f}",
    )
    col3.metric(
        "Total Orders",
        f"{filt_orders:,}",
        f"{(100.0 * filt_orders / overview['total_orders']):.1f}% of {overview['total_orders']:,}",
    )
    col4.metric(
        "Avg Order Value",
        f"${filt_aov:,.2f}",
        f"${filt_aov - overview['avg_order_value']:+,.2f} vs overall",
    )

    st.divider()

    # Interactive Chart 1 & Chart 2
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("RFM Segment Revenue & Customers")
        if filtered_rfm.empty:
            st.info("No customer records match the current filters.")
        else:
            seg_chart_df = (
                filtered_rfm.groupby("segment", as_index=False)
                .agg(customers=("customer_id", "count"), total_revenue=("monetary", "sum"))
            )
            seg_chart = (
                alt.Chart(seg_chart_df)
                .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
                .encode(
                    x=alt.X("total_revenue:Q", title="Total Revenue ($)", axis=alt.Axis(format="$,.0f")),
                    y=alt.Y("segment:N", sort=SEGMENT_ORDER, title="Segment"),
                    color=alt.Color(
                        "segment:N",
                        scale=alt.Scale(domain=SEGMENT_ORDER, range=[SEGMENT_COLORS[s] for s in SEGMENT_ORDER]),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("segment:N", title="Segment"),
                        alt.Tooltip("customers:Q", title="Customers", format=","),
                        alt.Tooltip("total_revenue:Q", title="Total Revenue", format="$,.2f"),
                    ],
                )
                .properties(height=340)
            )
            st.altair_chart(seg_chart, width="stretch")

    with c_right:
        st.subheader("Monthly Revenue Trend")
        if filtered_tx.empty:
            st.info("No transaction records match the current filters.")
        else:
            monthly_df = (
                filtered_tx.groupby("YearMonth", as_index=False)
                .agg(
                    monthly_revenue=("TotalAmount", "sum"),
                    orders=("InvoiceNo", "nunique"),
                    customers=("CustomerID", "nunique"),
                )
                .sort_values("YearMonth")
            )
            line_chart = (
                alt.Chart(monthly_df)
                .mark_line(point=True, strokeWidth=2.5, color="#1F4E78")
                .encode(
                    x=alt.X("YearMonth:N", title="Month", axis=alt.Axis(labelAngle=-45)),
                    y=alt.Y("monthly_revenue:Q", title="Revenue ($)", axis=alt.Axis(format="$,.0f")),
                    tooltip=[
                        alt.Tooltip("YearMonth:N", title="Month"),
                        alt.Tooltip("monthly_revenue:Q", title="Revenue", format="$,.2f"),
                        alt.Tooltip("orders:Q", title="Orders", format=","),
                        alt.Tooltip("customers:Q", title="Active Customers", format=","),
                    ],
                )
                .properties(height=340)
            )
            st.altair_chart(line_chart, width="stretch")

    # Interactive Chart 3: Recency vs Monetary Scatter
    st.subheader("Customer Recency vs. Monetary Value by Segment")
    if filtered_rfm.empty:
        st.info("Select at least one segment and country to view the scatter plot.")
    else:
        scatter_chart = (
            alt.Chart(filtered_rfm)
            .mark_circle(opacity=0.75)
            .encode(
                x=alt.X("recency_days:Q", title="Recency (Days Since Last Purchase)"),
                y=alt.Y("monetary:Q", title="Monetary Value ($)", axis=alt.Axis(format="$,.0f")),
                size=alt.Size("frequency:Q", title="Frequency (Orders)"),
                color=alt.Color(
                    "segment:N",
                    title="RFM Segment",
                    scale=alt.Scale(domain=SEGMENT_ORDER, range=[SEGMENT_COLORS[s] for s in SEGMENT_ORDER]),
                ),
                tooltip=[
                    alt.Tooltip("customer_id:N", title="Customer ID"),
                    alt.Tooltip("customer_name:N", title="Name"),
                    alt.Tooltip("country:N", title="Country"),
                    alt.Tooltip("segment:N", title="Segment"),
                    alt.Tooltip("rfm_code:N", title="RFM Code"),
                    alt.Tooltip("recency_days:Q", title="Recency (Days)"),
                    alt.Tooltip("frequency:Q", title="Orders"),
                    alt.Tooltip("monetary:Q", title="Monetary", format="$,.2f"),
                ],
            )
            .interactive()
            .properties(height=380)
        )
        st.altair_chart(scatter_chart, width="stretch")

    # Customer Explorer & Data Quality Audit
    st.subheader("Customer RFM Segment Explorer")
    st.dataframe(filtered_rfm, width="stretch", height=300)
    st.download_button(
        label="Download Filtered RFM Customers (CSV)",
        data=filtered_rfm.to_csv(index=False).encode("utf-8"),
        file_name="filtered_rfm_customers.csv",
        mime="text/csv",
    )

    with st.expander("Data Quality Cleaning Log (reports/data_quality_log.csv)"):
        st.dataframe(quality_df, width="stretch")


if __name__ == "__main__":
    main()
