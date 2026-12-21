"""Page 6: Machine Learning Sales Forecasting (Scikit-learn)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics import format_currency
from src.charts import actual_vs_predicted_scatter, forecast_timeline_chart
from src.exporter import dataframe_to_csv_bytes, plotly_fig_to_html_bytes
from src.ml_models import forecast_sales
from src.styling import apply_plotly_theme, get_theme, render_kpi_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Sales Forecasting (ML)",
        "Predict the next 30+ days of revenue or profit using chronological Scikit-learn time-series models with evaluation metrics.",
        badge_text="Actual vs Predicted Separated",
    )

    if df.empty:
        st.warning("No data available for forecasting.")
        return

    # Controls bar
    with st.container():
        c1, c2, c3, c4 = st.columns([1.2, 1.0, 1.0, 1.0])
        with c1:
            model_choice = st.selectbox(
                "Forecasting Model",
                ["Auto (Best R²)", "Ridge Regression", "Random Forest", "Gradient Boosting"],
                key="ml_model",
            )
        with c2:
            target_label = st.selectbox("Target Metric", ["Sales Revenue", "Profit"], key="ml_target")
            target_col = "sales" if target_label == "Sales Revenue" else "profit"
        with c3:
            horizon_days = st.slider("Forecast Horizon (Days)", min_value=7, max_value=90, value=30, step=1, key="ml_horizon")
        with c4:
            lookback_days = st.slider("Chart Lookback (Days)", min_value=60, max_value=365, value=120, step=15, key="ml_lookback")

    with st.spinner("Training & evaluating Scikit-learn forecasting models..."):
        res = forecast_sales(
            df,
            horizon_days=horizon_days,
            target_col=target_col,
            model_choice=model_choice,
        )

    if res.get("error"):
        st.warning(res["error"])
        return

    # Persist latest forecast result so PDF export on Insights page can include it
    st.session_state["latest_forecast_res"] = res

    metrics = res["metrics"]
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        chg = res["projected_change_pct"]
        render_kpi_card(
            f"Projected {horizon_days}d {target_label.split()[0]}",
            format_currency(res["predicted_total"], currency, compact=True),
            "🔮",
            subtext=f"vs {format_currency(res['recent_actual_total'], currency, compact=True)} recent",
            delta_text=f"{chg:+.1f}%",
            delta_positive=(chg >= 0),
        )
    with k2:
        render_kpi_card(
            "Avg Daily Forecast",
            format_currency(res["avg_daily_forecast"], currency),
            "📆",
            subtext=f"model: {res['selected_model']}",
        )
    with k3:
        render_kpi_card(
            "Holdout MAE",
            format_currency(metrics["MAE"], currency),
            "🎯",
            subtext="mean absolute error",
        )
    with k4:
        render_kpi_card(
            "Holdout RMSE",
            format_currency(metrics["RMSE"], currency),
            "📐",
            subtext="root mean sq error",
        )
    with k5:
        r2_val = metrics["R²"]
        wk_r2_txt = f"weekly R²: {res['weekly_r2']:.2f}" if res["weekly_r2"] is not None else f"MAPE: {metrics['MAPE %']:.1f}%"
        render_kpi_card(
            "Holdout R² Score",
            f"{r2_val:.3f}",
            "🧪",
            subtext=wk_r2_txt,
        )

    st.caption(
        "ℹ️ **Legend clarity:** Solid **navy/blue** line = **Actual** historical sales. "
        "Dotted **sky-blue** line = out-of-sample **Backtest Prediction** on the holdout period. "
        "Dashed **amber** line + shaded band = **Future Forecast** with empirical 90% confidence interval."
    )

    # Main forecast chart
    fc_fig = forecast_timeline_chart(res, lookback_days=lookback_days, mode=theme_mode, currency=currency)
    st.plotly_chart(fc_fig, width='stretch', key="ml_fc_chart")

    dl1, dl2 = st.columns([1, 1])
    with dl1:
        st.download_button(
            "📥 Download Forecast Schedule (CSV)",
            data=dataframe_to_csv_bytes(res["future_df"]),
            file_name=f"sales_forecast_next_{horizon_days}_days.csv",
            mime="text/csv",
            width='stretch',
        )
    with dl2:
        st.download_button(
            "🌐 Export Forecast Chart (HTML)",
            data=plotly_fig_to_html_bytes(fc_fig),
            file_name="sales_forecast_chart.html",
            mime="text/html",
            width='stretch',
        )

    # Model Evaluation Diagnostics
    render_section_header("Model Comparison & Diagnostic Evaluation", "Chronological 80/20 train-test split prevents time-series data leakage.")
    col_l, col_r = st.columns([1.1, 1.0])
    with col_l:
        st.markdown("##### Model Leaderboard (Sorted by Lowest RMSE)")
        st.dataframe(
            res["leaderboard"].style.format({
                "MAE": f"{currency}{{:.2f}}",
                "RMSE": f"{currency}{{:.2f}}",
                "R²": "{:.4f}",
                "MAPE %": "{:.1f}%",
            }),
            width='stretch',
            hide_index=True,
        )
        if not res["feature_importance"].empty:
            t = get_theme(theme_mode)
            fi_df = res["feature_importance"].head(8).iloc[::-1]
            fi_fig = px.bar(
                fi_df,
                x="Importance",
                y="Feature",
                orientation="h",
                color_discrete_sequence=[t["primary_light"]],
                title="Top Predictive Calendar & Seasonality Drivers",
            )
            fi_fig = apply_plotly_theme(fi_fig, theme_mode, height=290, title="Top Predictive Drivers")
            st.plotly_chart(fi_fig, width='stretch', key="ml_fi")
    with col_r:
        st.plotly_chart(
            actual_vs_predicted_scatter(res["holdout_df"], mode=theme_mode, currency=currency),
            width='stretch',
            key="ml_parity",
        )
        with st.expander(f"View Daily Forecast Table ({horizon_days} Days)"):
            ft = res["future_df"].copy()
            ft["date"] = ft["date"].dt.strftime("%Y-%m-%d")
            ft.columns = ["Date", "Predicted", "Lower 90%", "Upper 90%"]
            st.dataframe(
                ft.style.format({
                    "Predicted": f"{currency}{{:.2f}}",
                    "Lower 90%": f"{currency}{{:.2f}}",
                    "Upper 90%": f"{currency}{{:.2f}}",
                }),
                width='stretch',
                hide_index=True,
            )
