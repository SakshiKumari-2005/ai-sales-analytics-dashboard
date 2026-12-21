"""Page 5: Regional & City Sales Analysis."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import category_region_pivot, format_currency, grouped_summary
from src.charts import (
    heatmap_chart,
    horizontal_top_bar_chart,
    region_treemap_chart,
    revenue_vs_profit_grouped_bar,
)
from src.styling import render_kpi_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Regional Analysis",
        "Geographic sales distribution across regions and cities, margin efficiency, and category-region heatmaps.",
        badge_text=f"{df['city'].nunique() if not df.empty else 0} Active Cities",
    )

    if df.empty:
        st.warning("No regional data available for the selected filters.")
        return

    reg_sum = grouped_summary(df, "region")
    city_sum = grouped_summary(df, "city")

    # Regional KPIs
    top_reg = reg_sum.iloc[0]
    top_city = city_sum.iloc[0]
    best_margin_reg = reg_sum.loc[reg_sum["margin_pct"].idxmax()]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Top Region",
            str(top_reg["region"]),
            "🏆",
            subtext=f"{format_currency(top_reg['sales'], currency)} ({top_reg['sales_share_pct']:.1f}%)",
        )
    with c2:
        render_kpi_card(
            "Top City",
            str(top_city["city"]),
            "🏙️",
            subtext=format_currency(top_city["sales"], currency),
        )
    with c3:
        render_kpi_card(
            "Highest Margin Region",
            str(best_margin_reg["region"]),
            "💹",
            subtext=f"{best_margin_reg['margin_pct']:.1f}% profit margin",
        )
    with c4:
        render_kpi_card(
            "Markets Covered",
            f"{len(reg_sum)} Regions",
            "🌍",
            subtext=f"{len(city_sum)} unique cities",
        )

    # Region & City visual row
    render_section_header("Region & City Revenue Performance", "Side-by-side comparison of top geographic markets.")
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            revenue_vs_profit_grouped_bar(reg_sum, "region", "Revenue vs Profit by Region", mode=theme_mode, currency=currency),
            width='stretch',
            key="ra_reg_bar",
        )
    with col2:
        st.plotly_chart(
            horizontal_top_bar_chart(city_sum.head(10), "city", "sales", "Top 10 Cities by Revenue", mode=theme_mode, currency=currency, height=360),
            width='stretch',
            key="ra_city_bar",
        )

    # Treemap
    render_section_header("Interactive Market Hierarchy", "Click any region or city inside the treemap to drill down into categories.")
    st.plotly_chart(
        region_treemap_chart(df, mode=theme_mode, currency=currency),
        width='stretch',
        key="ra_treemap",
    )

    # Heatmap + table
    c_l, c_r = st.columns([1.2, 1.0])
    with c_l:
        piv_mode = st.radio("Heatmap Metric:", ["Sales", "Profit"], horizontal=True, key="ra_piv_m")
        piv = category_region_pivot(df, "sales" if piv_mode == "Sales" else "profit")
        st.plotly_chart(
            heatmap_chart(piv, f"{piv_mode} Heatmap: Category × Region", mode=theme_mode, currency=currency, height=350),
            width='stretch',
            key="ra_heat",
        )
    with c_r:
        st.markdown("<div style='height:2.1rem'></div>", unsafe_allow_html=True)
        st.dataframe(
            reg_sum[["region", "sales", "profit", "margin_pct", "orders", "customers", "aov", "sales_share_pct"]].rename(
                columns={
                    "region": "Region",
                    "sales": "Revenue",
                    "profit": "Profit",
                    "margin_pct": "Margin %",
                    "orders": "Orders",
                    "customers": "Customers",
                    "aov": "AOV",
                    "sales_share_pct": "Share %",
                }
            ).style.format({
                "Revenue": f"{currency}{{:.0f}}",
                "Profit": f"{currency}{{:.0f}}",
                "Margin %": "{:.1f}%",
                "AOV": f"{currency}{{:.0f}}",
                "Share %": "{:.1f}%",
            }),
            width='stretch',
            hide_index=True,
        )
