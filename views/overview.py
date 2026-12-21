"""Page 1: Executive Overview Dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import (
    compute_kpis,
    format_currency,
    format_number,
    grouped_summary,
    monthly_sales_summary,
    top_products,
)
from src.charts import (
    category_donut_chart,
    horizontal_top_bar_chart,
    monthly_revenue_profit_chart,
    payment_method_pie_chart,
    revenue_vs_profit_grouped_bar,
)
from src.exporter import (
    dataframe_to_csv_bytes,
    generate_pdf_report,
    kpis_to_csv_bytes,
    kpis_to_json_bytes,
    plotly_fig_to_html_bytes,
)
from src.insights import generate_business_insights
from src.styling import (
    render_insight_card,
    render_kpi_card,
    render_page_hero,
    render_section_header,
)


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Overview Dashboard",
        "Real-time executive snapshot of revenue, profitability, customers, and growth performance.",
        badge_text=f"{len(df):,} Records Active",
    )

    if df.empty:
        st.warning("No records match the current filters. Please broaden your filter selections in the sidebar.")
        return

    kpis = compute_kpis(df, full_df)

    # Row 1: 4 primary KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        g_sales = kpis["sales_growth_pct"]
        render_kpi_card(
            "Total Sales Revenue",
            format_currency(kpis["total_sales"], currency, compact=True),
            "💰",
            subtext=kpis["growth_label"] if g_sales is not None else "total filtered",
            delta_text=f"{g_sales:+.1f}%" if g_sales is not None else "",
            delta_positive=(g_sales >= 0) if g_sales is not None else None,
        )
    with c2:
        g_prof = kpis["profit_growth_pct"]
        render_kpi_card(
            "Total Profit",
            format_currency(kpis["total_profit"], currency, compact=True),
            "📈",
            subtext=kpis["growth_label"] if g_prof is not None else "net profit",
            delta_text=f"{g_prof:+.1f}%" if g_prof is not None else "",
            delta_positive=(g_prof >= 0) if g_prof is not None else None,
        )
    with c3:
        g_ord = kpis["orders_growth_pct"]
        render_kpi_card(
            "Total Orders",
            format_number(kpis["total_orders"]),
            "🧾",
            subtext=f"{format_number(kpis['total_units'])} units sold",
            delta_text=f"{g_ord:+.1f}%" if g_ord is not None else "",
            delta_positive=(g_ord >= 0) if g_ord is not None else None,
        )
    with c4:
        g_cust = kpis["customers_growth_pct"]
        render_kpi_card(
            "Total Customers",
            format_number(kpis["total_customers"]),
            "👥",
            subtext="active buyers",
            delta_text=f"{g_cust:+.1f}%" if g_cust is not None else "",
            delta_positive=(g_cust >= 0) if g_cust is not None else None,
        )

    st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

    # Row 2: 3 secondary KPIs
    c5, c6, c7 = st.columns(3)
    with c5:
        render_kpi_card(
            "Average Order Value",
            format_currency(kpis["avg_order_value"], currency),
            "🛒",
            subtext="revenue per unique order",
        )
    with c6:
        margin_val = kpis["profit_margin"]
        render_kpi_card(
            "Profit Margin",
            f"{margin_val:.1f}%",
            "⚖️",
            subtext="profit ÷ total revenue",
            delta_text="Healthy" if margin_val >= 20 else ("Thin" if margin_val >= 10 else "Low"),
            delta_positive=True if margin_val >= 20 else (None if margin_val >= 10 else False),
        )
    with c7:
        g_val = kpis["sales_growth_pct"]
        render_kpi_card(
            "Sales Growth %",
            f"{g_val:+.1f}%" if g_val is not None else "N/A",
            "🚀",
            subtext=kpis["growth_label"],
            delta_text="Expanding" if (g_val is not None and g_val >= 0) else ("Contracting" if g_val is not None else ""),
            delta_positive=(g_val >= 0) if g_val is not None else None,
        )

    # Main visual row
    render_section_header("Executive Performance Trends", "Revenue, profit trajectory, and category mix.")
    monthly = monthly_sales_summary(df)
    cat_sum = grouped_summary(df, "category")
    reg_sum = grouped_summary(df, "region")
    pay_sum = grouped_summary(df, "payment_method")
    top_p = top_products(df, metric="sales", n=8, ascending=False)

    col_left, col_right = st.columns([1.65, 1.0])
    with col_left:
        trend_fig = monthly_revenue_profit_chart(monthly, mode=theme_mode, currency=currency)
        st.plotly_chart(trend_fig, width='stretch', key="ov_trend")
    with col_right:
        cat_fig = category_donut_chart(cat_sum, mode=theme_mode, currency=currency)
        st.plotly_chart(cat_fig, width='stretch', key="ov_cat")

    # Secondary visual row
    col_a, col_b, col_c = st.columns([1.15, 1.15, 0.95])
    with col_a:
        st.plotly_chart(
            revenue_vs_profit_grouped_bar(reg_sum, "region", "Revenue vs Profit by Region", mode=theme_mode, currency=currency),
            width='stretch',
            key="ov_reg",
        )
    with col_b:
        st.plotly_chart(
            horizontal_top_bar_chart(top_p, "product_name", "sales", "Top 8 Best-Selling Products", mode=theme_mode, currency=currency, height=350),
            width='stretch',
            key="ov_top_p",
        )
    with col_c:
        st.plotly_chart(
            payment_method_pie_chart(pay_sum, mode=theme_mode, currency=currency),
            width='stretch',
            key="ov_pay",
        )

    # Automated Insights Snapshot
    render_section_header("AI-Generated Executive Highlights", "Key findings automatically calculated from the active filter slice.")
    insights = generate_business_insights(df, full_df, currency=currency)
    highlights = insights["highlights"][:3]
    if highlights:
        ic_cols = st.columns(len(highlights))
        for col, item in zip(ic_cols, highlights):
            with col:
                render_insight_card(item["title"], item["body"], item["metric"], item["tone"])

    # Quick Exports strip
    render_section_header("Quick Downloads & Executive Report", "Export filtered data, KPI summary, chart HTML, or generate a multi-page PDF report.")
    e1, e2, e3, e4, e5 = st.columns(5)
    with e1:
        st.download_button(
            "📄 Filtered Data (CSV)",
            data=dataframe_to_csv_bytes(df),
            file_name="filtered_sales_data.csv",
            mime="text/csv",
            width='stretch',
        )
    with e2:
        st.download_button(
            "📊 Summary KPIs (CSV)",
            data=kpis_to_csv_bytes(kpis),
            file_name="sales_kpis_summary.csv",
            mime="text/csv",
            width='stretch',
        )
    with e3:
        st.download_button(
            "🧩 KPIs (JSON)",
            data=kpis_to_json_bytes(kpis),
            file_name="sales_kpis_summary.json",
            mime="application/json",
            width='stretch',
        )
    with e4:
        st.download_button(
            "🌐 Trend Chart (HTML)",
            data=plotly_fig_to_html_bytes(trend_fig),
            file_name="monthly_sales_trend.html",
            mime="text/html",
            width='stretch',
        )
    with e5:
        if st.button("📑 Build PDF Report", type="primary", width='stretch', key="ov_build_pdf"):
            with st.spinner("Generating executive PDF report..."):
                pdf_bytes = generate_pdf_report(
                    df,
                    full_df=full_df,
                    insights=insights,
                    currency=currency,
                    filter_summary=filter_summary,
                )
                st.session_state["ov_pdf_bytes"] = pdf_bytes
        if "ov_pdf_bytes" in st.session_state:
            st.download_button(
                "⬇️ Download PDF",
                data=st.session_state["ov_pdf_bytes"],
                file_name="executive_sales_report.pdf",
                mime="application/pdf",
                width='stretch',
                key="ov_dl_pdf",
            )
