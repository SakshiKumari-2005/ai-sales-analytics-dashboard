"""Page 3: Product Performance — Top 10, Bottom Performers & Category Scoring."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import format_currency, grouped_summary, top_products
from src.charts import (
    horizontal_top_bar_chart,
    revenue_vs_profit_grouped_bar,
    scatter_profit_matrix,
)
from src.ml_models import identify_high_performing_categories
from src.styling import render_kpi_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Product Performance",
        "Identify best-selling SKUs, profit champions, margin erosion risks, and AI-scored high-performing categories.",
        badge_text=f"{df['product_name'].nunique() if not df.empty else 0} Active Products",
    )

    if df.empty:
        st.warning("No product data available for the selected filters.")
        return

    top_rev = top_products(df, metric="sales", n=10, ascending=False)
    top_prof = top_products(df, metric="profit", n=10, ascending=False)
    top_units = top_products(df, metric="units", n=10, ascending=False)
    all_prods = top_products(df, metric="sales", n=200, ascending=False)
    cat_scored = identify_high_performing_categories(df)

    # Highlight KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Top Product (Revenue)",
            str(top_rev.iloc[0]["product_name"])[:22],
            "🏆",
            subtext=format_currency(top_rev.iloc[0]["sales"], currency),
        )
    with c2:
        render_kpi_card(
            "Top Product (Profit)",
            str(top_prof.iloc[0]["product_name"])[:22],
            "💎",
            subtext=format_currency(top_prof.iloc[0]["profit"], currency),
        )
    with c3:
        best_cat = cat_scored.iloc[0] if not cat_scored.empty else None
        render_kpi_card(
            "Star Category",
            str(best_cat["category"]) if best_cat is not None else "N/A",
            "⭐",
            subtext=f"Score: {best_cat['performance_score']:.1f}/100" if best_cat is not None else "",
        )
    with c4:
        low_margin_cnt = int((all_prods["margin_pct"] < 10).sum())
        render_kpi_card(
            "Margin Alert SKUs",
            str(low_margin_cnt),
            "⚠️",
            subtext="products with <10% margin",
            delta_text="Action needed" if low_margin_cnt > 0 else "Healthy",
            delta_positive=False if low_margin_cnt > 0 else True,
        )

    # Top 10 side-by-side
    render_section_header("Top 10 Best-Selling vs Most Profitable Products", "Spot high-revenue items that may differ from profit leaders.")
    col_l, col_r = st.columns(2)
    with col_l:
        metric_toggle = st.radio("Rank Left Chart By:", ["Revenue", "Units Sold"], horizontal=True, key="pp_rank")
        if metric_toggle == "Revenue":
            st.plotly_chart(
                horizontal_top_bar_chart(top_rev, "product_name", "sales", "Top 10 Best-Selling Products (Revenue)", mode=theme_mode, currency=currency, height=410),
                width='stretch',
                key="pp_top_rev",
            )
        else:
            st.plotly_chart(
                horizontal_top_bar_chart(top_units, "product_name", "units", "Top 10 Products by Units Sold", mode=theme_mode, is_currency=False, height=410),
                width='stretch',
                key="pp_top_units",
            )
    with col_r:
        st.markdown("<div style='height:2.05rem'></div>", unsafe_allow_html=True)
        st.plotly_chart(
            horizontal_top_bar_chart(top_prof, "product_name", "profit", "Top 10 Most Profitable Products", mode=theme_mode, currency=currency, color_col="profit", height=410),
            width='stretch',
            key="pp_top_prof",
        )

    # Portfolio Bubble Matrix
    render_section_header("Portfolio Profitability Matrix", "Bubble size represents units sold; items below the dashed red line lose money.")
    st.plotly_chart(
        scatter_profit_matrix(all_prods, mode=theme_mode, currency=currency),
        width='stretch',
        key="pp_matrix",
    )

    # AI Category Performance Scorecard
    render_section_header("High-Performing Category Scorecard", "Composite score combining Revenue (40%), Profit Margin (35%), and Growth (25%).")
    c_left, c_right = st.columns([1.15, 1.0])
    with c_left:
        st.dataframe(
            cat_scored[["category", "sales", "profit", "margin_pct", "growth_pct", "performance_score", "tier"]].rename(
                columns={
                    "category": "Category",
                    "sales": "Revenue",
                    "profit": "Profit",
                    "margin_pct": "Margin %",
                    "growth_pct": "Half-Period Growth %",
                    "performance_score": "Score (0-100)",
                    "tier": "Tier",
                }
            ).style.format({
                "Revenue": f"{currency}{{:.0f}}",
                "Profit": f"{currency}{{:.0f}}",
                "Margin %": "{:.1f}%",
                "Half-Period Growth %": "{:+.1f}%",
                "Score (0-100)": "{:.1f}",
            }),
            width='stretch',
            hide_index=True,
        )
    with c_right:
        sub_sum = grouped_summary(df, "sub_category").head(10)
        st.plotly_chart(
            revenue_vs_profit_grouped_bar(sub_sum, "sub_category", "Top Sub-Categories: Revenue vs Profit", mode=theme_mode, currency=currency),
            width='stretch',
            key="pp_subcat",
        )

    # Low-performing SKUs watch table
    with st.expander("🔍 Inspect Lowest-Performing & Low-Margin Products"):
        bottom_prods = top_products(df, metric="profit", n=10, ascending=True)
        st.dataframe(
            bottom_prods[["product_name", "category", "sales", "profit", "margin_pct", "units", "avg_discount"]].rename(
                columns={
                    "product_name": "Product",
                    "category": "Category",
                    "sales": "Revenue",
                    "profit": "Profit",
                    "margin_pct": "Margin %",
                    "units": "Units",
                    "avg_discount": "Avg Discount",
                }
            ).style.format({
                "Revenue": f"{currency}{{:.0f}}",
                "Profit": f"{currency}{{:.0f}}",
                "Margin %": "{:.1f}%",
                "Avg Discount": "{:.1%}",
            }),
            width='stretch',
            hide_index=True,
        )
