"""PulseBI — AI-Powered Sales Analytics Dashboard (Main Streamlit Entry Point)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import filter_dataframe
from src.config import APP_SUBTITLE, APP_TITLE, NAV_ITEMS
from src.data_generator import load_or_create_sample_data
from src.styling import inject_custom_css
from views import (
    business_insights,
    customer_analytics,
    dataset_management,
    overview,
    product_performance,
    regional_analysis,
    sales_analysis,
    sales_forecasting,
)


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGE_ROUTER = {
    "overview": overview.render,
    "sales_analysis": sales_analysis.render,
    "product_performance": product_performance.render,
    "customer_analytics": customer_analytics.render,
    "regional_analysis": regional_analysis.render,
    "sales_forecasting": sales_forecasting.render,
    "business_insights": business_insights.render,
    "dataset_management": dataset_management.render,
}


@st.cache_data(show_spinner=False)
def _load_default_data() -> pd.DataFrame:
    return load_or_create_sample_data()


def _init_session_state() -> None:
    if "active_df" not in st.session_state:
        st.session_state["active_df"] = _load_default_data()
        st.session_state["dataset_source"] = "Built-in Sample Dataset"
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "light"
    if "currency" not in st.session_state:
        st.session_state["currency"] = "$"


def _build_sidebar(full_df: pd.DataFrame) -> tuple[str, pd.DataFrame, str]:
    with st.sidebar:
        # Executive Brand Header
        st.markdown(
            """
            <div class="bi-brand">
                <div class="bi-brand-icon">P</div>
                <div>
                    <div class="bi-brand-title">PulseBI</div>
                    <div class="bi-brand-sub">AI Sales Analytics</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Theme & Currency row
        t_col, c_col = st.columns([1.25, 0.95])
        with t_col:
            dark_on = st.toggle(
                "🌙 Dark Mode",
                value=(st.session_state["theme_mode"] == "dark"),
                key="sb_theme_toggle",
            )
            new_mode = "dark" if dark_on else "light"
            if new_mode != st.session_state["theme_mode"]:
                st.session_state["theme_mode"] = new_mode
                st.rerun()
        with c_col:
            currency = st.selectbox(
                "Currency",
                ["$", "₹", "€", "£"],
                index=["$", "₹", "€", "£"].index(st.session_state["currency"]),
                label_visibility="collapsed",
                key="sb_currency",
            )
            st.session_state["currency"] = currency

        st.markdown("<hr/>", unsafe_allow_html=True)

        # Navigation Menu
        st.markdown('<div class="bi-sidebar-section">Navigation</div>', unsafe_allow_html=True)
        nav_labels = [f"{icon}  {label}" for label, icon, _ in NAV_ITEMS]
        nav_keys = [key for _, _, key in NAV_ITEMS]
        selected_label = st.radio(
            "Navigate",
            nav_labels,
            label_visibility="collapsed",
            key="sb_nav",
        )
        active_key = nav_keys[nav_labels.index(selected_label)]

        st.markdown("<hr/>", unsafe_allow_html=True)

        # Global Interactive Filters
        st.markdown('<div class="bi-sidebar-section">Interactive Filters</div>', unsafe_allow_html=True)

        date_range = None
        if "order_date" in full_df.columns and full_df["order_date"].notna().any():
            min_date = full_df["order_date"].min().date()
            max_date = full_df["order_date"].max().date()
            picked = st.date_input(
                "Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="sb_dates",
            )
            if isinstance(picked, (tuple, list)) and len(picked) == 2:
                date_range = (picked[0], picked[1])
            elif isinstance(picked, (tuple, list)) and len(picked) == 1:
                date_range = (picked[0], max_date)

        def _multi_filter(label: str, col: str, key: str) -> list[str]:
            if col not in full_df.columns:
                return []
            opts = sorted(full_df[col].dropna().astype(str).unique().tolist())
            return st.multiselect(label, opts, default=[], placeholder=f"All {label}", key=key)

        sel_cats = _multi_filter("Product Categories", "category", "sb_cats")
        sel_regs = _multi_filter("Regions", "region", "sb_regs")
        sel_segs = _multi_filter("Customer Segments", "customer_segment", "sb_segs")
        sel_pays = _multi_filter("Payment Methods", "payment_method", "sb_pays")

        if st.button("Reset All Filters", width='stretch', key="sb_reset"):
            for k in ("sb_dates", "sb_cats", "sb_regs", "sb_segs", "sb_pays"):
                st.session_state.pop(k, None)
            st.rerun()

        filtered_df = filter_dataframe(
            full_df,
            date_range=date_range,
            categories=sel_cats or None,
            regions=sel_regs or None,
            segments=sel_segs or None,
            payment_methods=sel_pays or None,
        )

        # Compact filter description for PDF reports & badges
        parts = []
        if date_range:
            parts.append(f"{date_range[0]} to {date_range[1]}")
        if sel_cats:
            parts.append(f"Categories: {', '.join(sel_cats[:3])}{'...' if len(sel_cats) > 3 else ''}")
        if sel_regs:
            parts.append(f"Regions: {', '.join(sel_regs)}")
        if sel_segs:
            parts.append(f"Segments: {', '.join(sel_segs)}")
        if sel_pays:
            parts.append(f"Payments: {', '.join(sel_pays[:2])}{'...' if len(sel_pays) > 2 else ''}")
        filter_summary = " | ".join(parts) if parts else "All records (no active filters)"

        st.markdown("<hr/>", unsafe_allow_html=True)
        st.caption(f"📁 **{st.session_state.get('dataset_source', 'Sample Data')}**")
        st.caption(f"Showing **{len(filtered_df):,}** of **{len(full_df):,}** rows")
        st.caption(f"{APP_SUBTITLE}")

    return active_key, filtered_df, filter_summary


def main() -> None:
    _init_session_state()
    theme_mode = st.session_state["theme_mode"]
    # Build sidebar first so theme toggle triggers immediate CSS update
    full_df = st.session_state["active_df"]
    if not isinstance(full_df, pd.DataFrame) or full_df.empty:
        full_df = _load_default_data()
        st.session_state["active_df"] = full_df
    if "order_date" in full_df.columns:
        full_df["order_date"] = pd.to_datetime(full_df["order_date"], errors="coerce")

    inject_custom_css(theme_mode)
    active_key, filtered_df, filter_summary = _build_sidebar(full_df)
    currency = st.session_state["currency"]

    try:
        render_fn = PAGE_ROUTER.get(active_key, overview.render)
        render_fn(
            df=filtered_df,
            full_df=full_df,
            theme_mode=theme_mode,
            currency=currency,
            filter_summary=filter_summary,
        )
    except Exception as exc:
        st.error(
            f"An unexpected error occurred while rendering this section: **{exc}**. "
            "Try resetting filters or reloading your dataset from **Dataset Management**."
        )
        with st.expander("Technical Error Details"):
            st.exception(exc)


if __name__ == "__main__":
    main()
