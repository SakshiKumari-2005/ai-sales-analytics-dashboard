"""Page 7: Automated Business Insights & Strategic Recommendations."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.exporter import generate_pdf_report, kpis_to_csv_bytes
from src.insights import generate_business_insights
from src.styling import render_insight_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Business Insights & AI Recommendations",
        "Plain-English findings, anomalies, customer patterns, and strategic actions generated directly from your data.",
        badge_text="Zero Hardcoded Rules",
    )

    if df.empty:
        st.warning("No data available to generate insights.")
        return

    insights = generate_business_insights(df, full_df, currency=currency)

    # Top Executive Highlights
    render_section_header("🔍 Key Business Findings", "Automatically detected from revenue, profit, margin, and regional trends.")
    hl = insights["highlights"]
    for i in range(0, len(hl), 2):
        cols = st.columns(2)
        for j, col in enumerate(cols):
            if i + j < len(hl):
                item = hl[i + j]
                with col:
                    render_insight_card(item["title"], item["body"], item["metric"], item["tone"])

    # Purchasing Patterns
    render_section_header("🛒 Customer Purchasing Patterns", "Behavioral signals around timing, retention, segments, and payment preferences.")
    pats = insights["patterns"]
    if pats:
        p_cols = st.columns(min(2, len(pats)))
        for idx, item in enumerate(pats):
            with p_cols[idx % len(p_cols)]:
                render_insight_card(item["title"], item["body"], item["metric"], item["tone"])

    # Actionable Recommendations
    render_section_header("🎯 Strategic Recommendations", "Prioritized, data-backed next steps to grow revenue and protect margins.")
    recs = insights["recommendations"]
    if recs:
        for item in recs:
            render_insight_card(item["title"], item["body"], item["metric"], item["tone"])
    else:
        st.info("Your filtered dataset shows stable metrics with no immediate risk alerts.")

    # Export Briefing Pack
    render_section_header("📤 Export Executive Briefing", "Share insights and recommendations with stakeholders in one click.")
    c1, c2, c3 = st.columns([1.2, 1.2, 2.0])
    with c1:
        if st.button("📑 Generate Full PDF Report", type="primary", width='stretch', key="bi_build_pdf"):
            with st.spinner("Compiling executive PDF briefing..."):
                pdf_bytes = generate_pdf_report(
                    df,
                    full_df=full_df,
                    insights=insights,
                    forecast_res=st.session_state.get("latest_forecast_res"),
                    currency=currency,
                    filter_summary=filter_summary,
                )
                st.session_state["bi_pdf_bytes"] = pdf_bytes
    with c2:
        st.download_button(
            "📊 Download KPIs (CSV)",
            data=kpis_to_csv_bytes(insights["kpis"]),
            file_name="business_insights_kpis.csv",
            mime="text/csv",
            width='stretch',
        )
    if "bi_pdf_bytes" in st.session_state:
        with c3:
            st.download_button(
                "⬇️ Download Executive PDF Report",
                data=st.session_state["bi_pdf_bytes"],
                file_name="pulsebi_executive_insights_report.pdf",
                mime="application/pdf",
                width='stretch',
            )
