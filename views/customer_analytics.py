"""Page 4: Customer Analytics & K-Means RFM Clustering."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import compute_rfm, format_currency, grouped_summary
from src.charts import (
    cluster_pca_scatter,
    elbow_silhouette_chart,
    horizontal_top_bar_chart,
    revenue_vs_profit_grouped_bar,
)
from src.exporter import dataframe_to_csv_bytes
from src.ml_models import segment_customers_kmeans
from src.styling import render_kpi_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Customer Analytics",
        "Understand buyer segments, retention behavior, lifetime value, and AI-driven K-Means RFM clustering.",
        badge_text="RFM + K-Means ML",
    )

    if df.empty:
        st.warning("No customer data available for the selected filters.")
        return

    rfm = compute_rfm(df)
    seg_sum = grouped_summary(df, "customer_segment")
    repeat_rate = float((rfm["frequency"] > 1).mean() * 100.0) if not rfm.empty else 0.0
    avg_ltv = float(rfm["monetary"].mean()) if not rfm.empty else 0.0
    avg_freq = float(rfm["frequency"].mean()) if not rfm.empty else 0.0

    # Summary KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Unique Customers", f"{len(rfm):,}", "👥", subtext="active in selection")
    with c2:
        render_kpi_card("Repeat Buyer Rate", f"{repeat_rate:.1f}%", "🔁", subtext="customers with 2+ orders")
    with c3:
        render_kpi_card("Avg Customer Revenue", format_currency(avg_ltv, currency), "💎", subtext="period spend / customer")
    with c4:
        render_kpi_card("Avg Orders / Customer", f"{avg_freq:.2f}", "📦", subtext="purchase frequency")

    # Traditional Segment Analysis
    render_section_header("Customer Segment Performance", "Compare revenue, profit, and top spenders across business segments.")
    col1, col2 = st.columns([1.15, 1.0])
    with col1:
        st.plotly_chart(
            revenue_vs_profit_grouped_bar(seg_sum, "customer_segment", "Revenue vs Profit by Segment", mode=theme_mode, currency=currency),
            width='stretch',
            key="ca_seg_bar",
        )
    with col2:
        top_cust = rfm.head(10).copy()
        st.plotly_chart(
            horizontal_top_bar_chart(top_cust, "customer_name", "monetary", "Top 10 Customers by Revenue", mode=theme_mode, currency=currency, height=360),
            width='stretch',
            key="ca_top_cust",
        )

    # Machine Learning K-Means Segmentation
    render_section_header("K-Means Customer Segmentation (RFM Clustering)", "Standardized Recency, log(Frequency), and log(Monetary) features clustered via Scikit-learn.")
    ctrl_col, info_col = st.columns([1, 2.6])
    with ctrl_col:
        k_val = st.slider("Number of Clusters (K)", min_value=2, max_value=6, value=4, step=1, key="ca_k")
    res = segment_customers_kmeans(df, n_clusters=k_val)

    if res.get("error"):
        st.warning(res["error"])
        return

    with info_col:
        st.info(
            f"**Silhouette Score:** `{res['silhouette_score']:.3f}`  |  "
            f"**PCA 2D Explained Variance:** `{res['explained_variance_pct']:.1f}%`  |  "
            f"Higher silhouette indicates tighter, better-separated customer groups."
        )

    sc_col, el_col = st.columns([1.35, 1.0])
    with sc_col:
        st.plotly_chart(
            cluster_pca_scatter(res["rfm_clustered"], res["explained_variance_pct"], mode=theme_mode, currency=currency),
            width='stretch',
            key="ca_pca",
        )
    with el_col:
        st.plotly_chart(
            elbow_silhouette_chart(res["elbow_df"], mode=theme_mode),
            width='stretch',
            key="ca_elbow",
        )

    st.markdown("##### Cluster Persona Summary")
    cs = res["cluster_summary"][[
        "persona", "customers", "avg_recency", "avg_frequency", "avg_monetary", "total_revenue", "total_profit", "avg_aov"
    ]].copy()
    cs.columns = [
        "Customer Persona", "Customers", "Avg Recency (d)", "Avg Frequency",
        "Avg Spend", "Total Revenue", "Total Profit", "Avg Order Value",
    ]
    st.dataframe(
        cs.style.format({
            "Avg Recency (d)": "{:.0f}",
            "Avg Frequency": "{:.2f}",
            "Avg Spend": f"{currency}{{:.0f}}",
            "Total Revenue": f"{currency}{{:.0f}}",
            "Total Profit": f"{currency}{{:.0f}}",
            "Avg Order Value": f"{currency}{{:.0f}}",
        }),
        width='stretch',
        hide_index=True,
    )

    with st.expander("Explore & Export Clustered Customer Directory"):
        export_rfm = res["rfm_clustered"][[
            "customer_id", "customer_name", "customer_segment", "region",
            "persona", "recency", "frequency", "monetary", "total_profit", "avg_order_value"
        ]].copy()
        st.dataframe(export_rfm.head(150), width='stretch', hide_index=True)
        st.download_button(
            "📥 Download Segmented Customers (CSV)",
            data=dataframe_to_csv_bytes(export_rfm),
            file_name="customer_kmeans_segments.csv",
            mime="text/csv",
        )
