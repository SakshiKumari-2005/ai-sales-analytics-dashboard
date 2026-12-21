"""Page 2: Sales Analysis — Trends, Heatmaps, Payments & Comparisons."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import (
    category_region_pivot,
    daily_sales_series,
    grouped_summary,
    month_dow_heatmap_data,
    monthly_sales_summary,
    yearly_sales_summary,
)
from src.charts import (
    daily_performance_chart,
    heatmap_chart,
    monthly_revenue_profit_chart,
    payment_method_pie_chart,
    revenue_vs_profit_grouped_bar,
    yearly_sales_chart,
)
from src.exporter import plotly_fig_to_html_bytes
from src.styling import render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Sales Analysis",
        "Granular monthly, yearly, and daily trends alongside category profitability, payment mix, and seasonal heatmaps.",
        badge_text="Multi-Granularity Analytics",
    )

    if df.empty:
        st.warning("No data available for the selected filters.")
        return

    tab_time, tab_mix, tab_heat = st.tabs(["📅 Time Trends", "💳 Category & Payment Mix", "🔥 Activity Heatmaps"])

    with tab_time:
        gran = st.radio(
            "Select trend view:",
            ["Monthly Trend", "Yearly Comparison", "Daily Performance (MA 7/30)"],
            horizontal=True,
            key="sa_gran",
        )
        if gran == "Monthly Trend":
            monthly = monthly_sales_summary(df)
            fig = monthly_revenue_profit_chart(monthly, mode=theme_mode, currency=currency)
            st.plotly_chart(fig, width='stretch', key="sa_monthly")
            st.download_button(
                "🌐 Export Chart (HTML)",
                data=plotly_fig_to_html_bytes(fig),
                file_name="sales_monthly_trend.html",
                mime="text/html",
            )
            with st.expander("View Monthly Summary Table"):
                disp = monthly[["month_label", "sales", "profit", "margin_pct", "orders", "customers", "mom_growth_pct"]].copy()
                disp.columns = ["Month", "Revenue", "Profit", "Margin %", "Orders", "Customers", "MoM Growth %"]
                st.dataframe(
                    disp.style.format({
                        "Revenue": f"{currency}{{:.0f}}",
                        "Profit": f"{currency}{{:.0f}}",
                        "Margin %": "{:.1f}%",
                        "MoM Growth %": lambda v: f"{v:+.1f}%" if pd.notna(v) else "—",
                    }),
                    width='stretch',
                    hide_index=True,
                )
        elif gran == "Yearly Comparison":
            yearly = yearly_sales_summary(df)
            fig = yearly_sales_chart(yearly, mode=theme_mode, currency=currency)
            st.plotly_chart(fig, width='stretch', key="sa_yearly")
            disp = yearly[["year", "sales", "profit", "margin_pct", "orders", "customers", "yoy_growth_pct"]].copy()
            disp.columns = ["Year", "Revenue", "Profit", "Margin %", "Orders", "Customers", "YoY Growth %"]
            st.dataframe(
                disp.style.format({
                    "Revenue": f"{currency}{{:.0f}}",
                    "Profit": f"{currency}{{:.0f}}",
                    "Margin %": "{:.1f}%",
                    "YoY Growth %": lambda v: f"{v:+.1f}%" if pd.notna(v) else "—",
                }),
                width='stretch',
                hide_index=True,
            )
        else:
            daily = daily_sales_series(df)
            fig = daily_performance_chart(daily, mode=theme_mode, currency=currency)
            st.plotly_chart(fig, width='stretch', key="sa_daily")
            st.download_button(
                "🌐 Export Chart (HTML)",
                data=plotly_fig_to_html_bytes(fig),
                file_name="sales_daily_performance.html",
                mime="text/html",
            )

    with tab_mix:
        cat_sum = grouped_summary(df, "category")
        pay_sum = grouped_summary(df, "payment_method")
        seg_sum = grouped_summary(df, "customer_segment")

        c1, c2 = st.columns([1.35, 1.0])
        with c1:
            st.plotly_chart(
                revenue_vs_profit_grouped_bar(cat_sum, "category", "Revenue vs Profit by Product Category", mode=theme_mode, currency=currency),
                width='stretch',
                key="sa_cat_bar",
            )
        with c2:
            st.plotly_chart(
                payment_method_pie_chart(pay_sum, mode=theme_mode, currency=currency),
                width='stretch',
                key="sa_pay_pie",
            )

        render_section_header("Customer Segment Revenue vs Profit", "Compare volume and profitability across buyer segments.")
        st.plotly_chart(
            revenue_vs_profit_grouped_bar(seg_sum, "customer_segment", "Revenue vs Profit by Customer Segment", mode=theme_mode, currency=currency),
            width='stretch',
            key="sa_seg_bar",
        )

        with st.expander("Payment Method Detailed Breakdown"):
            p_disp = pay_sum[["payment_method", "sales", "profit", "margin_pct", "orders", "aov", "sales_share_pct"]].copy()
            p_disp.columns = ["Payment Method", "Revenue", "Profit", "Margin %", "Orders", "AOV", "Share %"]
            st.dataframe(
                p_disp.style.format({
                    "Revenue": f"{currency}{{:.0f}}",
                    "Profit": f"{currency}{{:.0f}}",
                    "Margin %": "{:.1f}%",
                    "AOV": f"{currency}{{:.0f}}",
                    "Share %": "{:.1f}%",
                }),
                width='stretch',
                hide_index=True,
            )

    with tab_heat:
        c1, c2 = st.columns(2)
        with c1:
            piv_cr = category_region_pivot(df, "sales")
            st.plotly_chart(
                heatmap_chart(piv_cr, "Sales Heatmap: Category × Region", mode=theme_mode, currency=currency, height=370),
                width='stretch',
                key="sa_heat_cr",
            )
        with c2:
            piv_dm = month_dow_heatmap_data(df)
            st.plotly_chart(
                heatmap_chart(piv_dm, "Sales Heatmap: Day of Week × Month", mode=theme_mode, currency=currency, height=370),
                width='stretch',
                key="sa_heat_dm",
            )
