"""Reusable interactive Plotly visualization builders styled for Light & Dark modes."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.styling import apply_plotly_theme, get_theme


def monthly_revenue_profit_chart(monthly_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Dual-series line & bar combo showing monthly revenue, profit, and margin."""
    t = get_theme(mode)
    fig = go.Figure()
    if monthly_df.empty:
        return apply_plotly_theme(fig, mode, title="Monthly Revenue & Profit")

    fig.add_trace(
        go.Bar(
            x=monthly_df["month_label"],
            y=monthly_df["sales"],
            name="Revenue",
            marker=dict(color=t["primary"], opacity=0.88),
            hovertemplate=f"<b>%{{x}}</b><br>Revenue: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month_label"],
            y=monthly_df["profit"],
            name="Profit",
            mode="lines+markers",
            line=dict(color=t["accent"], width=3),
            marker=dict(size=6, color=t["accent"]),
            hovertemplate=f"<b>%{{x}}</b><br>Profit: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=380, title="Monthly Revenue vs Profit Trend")
    fig.update_layout(
        yaxis_title=f"Amount ({currency})",
        xaxis_tickangle=-35,
        hovermode="x unified",
        bargap=0.28,
    )
    return fig


def yearly_sales_chart(yearly_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Grouped bar chart comparing annual revenue and profit."""
    t = get_theme(mode)
    fig = go.Figure()
    if yearly_df.empty:
        return apply_plotly_theme(fig, mode, title="Yearly Sales Comparison")

    fig.add_trace(
        go.Bar(
            x=yearly_df["year"],
            y=yearly_df["sales"],
            name="Revenue",
            marker_color=t["primary"],
            text=[f"{currency}{v/1e3:,.0f}K" for v in yearly_df["sales"]],
            textposition="outside",
            hovertemplate=f"<b>%{{x}}</b><br>Revenue: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=yearly_df["year"],
            y=yearly_df["profit"],
            name="Profit",
            marker_color=t["accent"],
            text=[f"{currency}{v/1e3:,.0f}K" for v in yearly_df["profit"]],
            textposition="outside",
            hovertemplate=f"<b>%{{x}}</b><br>Profit: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=360, title="Yearly Revenue & Profit Comparison")
    fig.update_layout(barmode="group", yaxis_title=f"Amount ({currency})", uniformtext_minsize=8)
    return fig


def daily_performance_chart(daily_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Daily sales performance line chart with 7-day and 30-day moving averages."""
    t = get_theme(mode)
    fig = go.Figure()
    if daily_df.empty:
        return apply_plotly_theme(fig, mode, title="Daily Sales Performance")

    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["sales"],
            name="Daily Sales",
            mode="lines",
            line=dict(color=t["accent"], width=1.2),
            opacity=0.48,
            hovertemplate=f"<b>%{{x|%Y-%m-%d}}</b><br>Daily Sales: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["ma_7"],
            name="7-Day Avg",
            mode="lines",
            line=dict(color=t["primary_light"], width=2.2),
            hovertemplate=f"7D MA: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["ma_30"],
            name="30-Day Avg",
            mode="lines",
            line=dict(color=t["primary"], width=2.8),
            hovertemplate=f"30D MA: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=360, title="Daily Sales Performance & Moving Averages")
    fig.update_layout(yaxis_title=f"Sales ({currency})", hovermode="x unified")
    return fig


def category_donut_chart(cat_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Clean donut chart of sales share by product category."""
    t = get_theme(mode)
    fig = go.Figure()
    if cat_df.empty:
        return apply_plotly_theme(fig, mode, title="Sales by Category")

    fig.add_trace(
        go.Pie(
            labels=cat_df["category"],
            values=cat_df["sales"],
            hole=0.58,
            marker=dict(colors=t["chart_sequence"], line=dict(color=t["surface"], width=2)),
            textinfo="percent+label",
            textposition="outside",
            hovertemplate=f"<b>%{{label}}</b><br>Revenue: {currency}%{{value:,.0f}}<br>Share: %{{percent}}<extra></extra>",
        )
    )
    total = cat_df["sales"].sum()
    fig = apply_plotly_theme(fig, mode, height=360, title="Revenue Share by Category")
    fig.update_layout(
        showlegend=False,
        annotations=[
            dict(
                text=f"<b>{currency}{total/1e6:.2f}M</b><br><span style='font-size:10px;color:{t['text_muted']}'>Total</span>"
                if total >= 1e6
                else f"<b>{currency}{total/1e3:,.0f}K</b><br><span style='font-size:10px;color:{t['text_muted']}'>Total</span>",
                x=0.5, y=0.5, font_size=14, showarrow=False, font_color=t["text"],
            )
        ],
    )
    return fig


def revenue_vs_profit_grouped_bar(
    agg_df: pd.DataFrame,
    group_col: str,
    title: str,
    mode: str = "light",
    currency: str = "$",
) -> go.Figure:
    """Side-by-side Revenue vs Profit comparison across any category/region/segment."""
    t = get_theme(mode)
    fig = go.Figure()
    if agg_df.empty:
        return apply_plotly_theme(fig, mode, title=title)

    fig.add_trace(
        go.Bar(
            x=agg_df[group_col],
            y=agg_df["sales"],
            name="Revenue",
            marker_color=t["primary"],
            hovertemplate=f"<b>%{{x}}</b><br>Revenue: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=agg_df[group_col],
            y=agg_df["profit"],
            name="Profit",
            marker_color=t["accent"],
            hovertemplate=f"<b>%{{x}}</b><br>Profit: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=360, title=title)
    fig.update_layout(barmode="group", yaxis_title=f"Amount ({currency})", bargap=0.25)
    return fig


def horizontal_top_bar_chart(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    mode: str = "light",
    currency: str = "$",
    is_currency: bool = True,
    color_col: str | None = None,
    height: int = 390,
) -> go.Figure:
    """Horizontal ranked bar chart ideal for Top 10 products or cities."""
    t = get_theme(mode)
    if df.empty:
        return apply_plotly_theme(go.Figure(), mode, title=title)

    plot_df = df.iloc[::-1].copy()
    prefix = currency if is_currency else ""
    text_labels = [
        f"{prefix}{v/1e3:,.1f}K" if (is_currency and abs(v) >= 1000) else f"{prefix}{v:,.0f}"
        for v in plot_df[value_col]
    ]

    if color_col and color_col in plot_df.columns:
        bar_colors = np.where(plot_df[value_col] < 0, t["danger"], t["primary_light"])
    else:
        bar_colors = [t["danger"] if v < 0 else t["primary"] for v in plot_df[value_col]]

    fig = go.Figure(
        go.Bar(
            y=plot_df[label_col],
            x=plot_df[value_col],
            orientation="h",
            marker=dict(color=bar_colors, line=dict(width=0)),
            text=text_labels,
            textposition="outside",
            hovertemplate=f"<b>%{{y}}</b><br>{value_col.title()}: {prefix}%{{x:,.2f}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=height, title=title)
    fig.update_layout(
        margin=dict(l=16, r=56, t=48, b=16),
        xaxis_title=f"{value_col.replace('_', ' ').title()} ({currency})" if is_currency else value_col.replace("_", " ").title(),
        yaxis=dict(automargin=True),
    )
    return fig


def payment_method_pie_chart(pay_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Donut chart visualizing revenue distribution across payment methods."""
    t = get_theme(mode)
    fig = go.Figure()
    if pay_df.empty:
        return apply_plotly_theme(fig, mode, title="Sales by Payment Method")

    fig.add_trace(
        go.Pie(
            labels=pay_df["payment_method"],
            values=pay_df["sales"],
            hole=0.52,
            marker=dict(colors=t["chart_sequence"], line=dict(color=t["surface"], width=2)),
            textinfo="percent+label",
            hovertemplate=f"<b>%{{label}}</b><br>Sales: {currency}%{{value:,.0f}}<br>Share: %{{percent}}<extra></extra>",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=350, title="Sales by Payment Method")
    fig.update_layout(showlegend=False)
    return fig


def heatmap_chart(pivot_df: pd.DataFrame, title: str, mode: str = "light", currency: str = "$", height: int = 350) -> go.Figure:
    """Clean annotated Plotly heatmap for Category×Region or Day×Month matrices."""
    t = get_theme(mode)
    if pivot_df.empty:
        return apply_plotly_theme(go.Figure(), mode, title=title)

    z = pivot_df.values
    text = [
        [f"{currency}{val/1e3:,.1f}K" if abs(val) >= 1000 else f"{currency}{val:,.0f}" for val in row]
        for row in z
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=list(pivot_df.columns),
            y=list(pivot_df.index),
            colorscale=t["heatmap_scale"],
            text=text,
            texttemplate="%{text}",
            textfont=dict(size=10),
            hovertemplate=f"<b>%{{y}} × %{{x}}</b><br>Sales: {currency}%{{z:,.0f}}<extra></extra>",
            colorbar=dict(title=f"Sales ({currency})", thickness=12),
        )
    )
    fig = apply_plotly_theme(fig, mode, height=height, title=title)
    fig.update_layout(margin=dict(l=16, r=24, t=48, b=24))
    return fig


def region_treemap_chart(df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Hierarchical Region → City → Category sales treemap."""
    t = get_theme(mode)
    if df.empty:
        return apply_plotly_theme(go.Figure(), mode, title="Regional Hierarchy Treemap")

    agg = df.groupby(["region", "city", "category"], as_index=False)[["sales", "profit"]].sum()
    agg["margin_pct"] = np.where(agg["sales"] > 0, agg["profit"] / agg["sales"] * 100.0, 0.0)

    fig = px.treemap(
        agg,
        path=[px.Constant("All Regions"), "region", "city", "category"],
        values="sales",
        color="margin_pct",
        color_continuous_scale=t["heatmap_scale"],
        hover_data={"sales": ":,.0f", "profit": ":,.0f", "margin_pct": ":.1f"},
    )
    fig.update_traces(
        textinfo="label+percent parent",
        hovertemplate=f"<b>%{{label}}</b><br>Sales: {currency}%{{value:,.0f}}<br>Margin: %{{color:.1f}}%<extra></extra>",
    )
    fig = apply_plotly_theme(fig, mode, height=430, title="Sales Treemap: Region → City → Category (Color = Margin %)")
    return fig


def scatter_profit_matrix(
    prod_df: pd.DataFrame,
    mode: str = "light",
    currency: str = "$",
    title: str = "Product Portfolio: Revenue vs Profit Margin",
) -> go.Figure:
    """Bubble matrix comparing Revenue, Profit Margin %, and Units Sold per product."""
    t = get_theme(mode)
    if prod_df.empty:
        return apply_plotly_theme(go.Figure(), mode, title=title)

    fig = px.scatter(
        prod_df,
        x="sales",
        y="margin_pct",
        size="units",
        color="category",
        hover_name="product_name",
        color_discrete_sequence=t["chart_sequence"],
        size_max=40,
        labels={"sales": f"Revenue ({currency})", "margin_pct": "Profit Margin (%)", "units": "Units"},
    )
    fig.add_hline(y=0, line_dash="dash", line_color=t["danger"], opacity=0.7)
    fig = apply_plotly_theme(fig, mode, height=410, title=title)
    fig.update_layout(xaxis_title=f"Total Revenue ({currency})", yaxis_title="Profit Margin (%)")
    return fig


def forecast_timeline_chart(
    forecast_res: dict,
    lookback_days: int = 120,
    mode: str = "light",
    currency: str = "$",
) -> go.Figure:
    """Plot Actual historical sales vs Holdout predictions and Future N-day forecast.

    Clearly distinguishes Actual data (solid navy/blue) from Predicted data
    (dashed amber/gold line with shaded 90% confidence interval).
    """
    t = get_theme(mode)
    fig = go.Figure()
    hist_df = forecast_res["history_df"].tail(lookback_days)
    holdout_df = forecast_res["holdout_df"]
    future_df = forecast_res["future_df"]
    target_label = forecast_res["target_col"].title()

    # Actual historical series
    fig.add_trace(
        go.Scatter(
            x=hist_df["date"],
            y=hist_df["actual"],
            name="Actual",
            mode="lines",
            line=dict(color=t["primary"], width=2.2),
            hovertemplate=f"<b>%{{x|%Y-%m-%d}}</b><br>Actual {target_label}: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )

    # Holdout predicted series (backtest comparison)
    fig.add_trace(
        go.Scatter(
            x=holdout_df["date"],
            y=holdout_df["predicted"],
            name="Backtest Prediction",
            mode="lines",
            line=dict(color=t["accent"], width=2, dash="dot"),
            hovertemplate=f"<b>%{{x|%Y-%m-%d}}</b><br>Predicted: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )

    # 90% Confidence band for future forecast
    fig.add_trace(
        go.Scatter(
            x=pd.concat([future_df["date"], future_df["date"].iloc[::-1]]),
            y=pd.concat([future_df["upper_bound"], future_df["lower_bound"].iloc[::-1]]),
            fill="toself",
            fillcolor=t["forecast_band"],
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="90% Forecast Band",
        )
    )

    # Future forecast line (connect last actual point smoothly)
    last_actual = hist_df.iloc[-1]
    f_dates = pd.concat([pd.Series([last_actual["date"]]), future_df["date"]], ignore_index=True)
    f_vals = pd.concat([pd.Series([last_actual["actual"]]), future_df["predicted"]], ignore_index=True)
    fig.add_trace(
        go.Scatter(
            x=f_dates,
            y=f_vals,
            name=f"Forecast (Next {forecast_res['horizon_days']}d)",
            mode="lines+markers",
            line=dict(color=t["forecast"], width=2.8, dash="dash"),
            marker=dict(size=4, color=t["forecast"]),
            hovertemplate=f"<b>%{{x|%Y-%m-%d}}</b><br>Forecast: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )

    # Divider line marking start of forecast
    forecast_start = last_actual["date"]
    fig.add_vline(
        x=forecast_start.timestamp() * 1000,
        line_width=1.5,
        line_dash="dash",
        line_color=t["text_muted"],
        annotation_text="Forecast Start →",
        annotation_position="top left",
        annotation_font=dict(color=t["text_muted"], size=11),
    )

    fig = apply_plotly_theme(
        fig,
        mode,
        height=440,
        title=f"Actual vs Predicted {target_label} ({forecast_res['selected_model']})",
    )
    fig.update_layout(yaxis_title=f"{target_label} ({currency})", hovermode="x unified")
    return fig


def actual_vs_predicted_scatter(holdout_df: pd.DataFrame, mode: str = "light", currency: str = "$") -> go.Figure:
    """Parity scatter plot comparing Actual vs Predicted holdout values."""
    t = get_theme(mode)
    fig = go.Figure()
    if holdout_df.empty:
        return apply_plotly_theme(fig, mode, title="Actual vs Predicted Parity")

    max_val = float(max(holdout_df["actual"].max(), holdout_df["predicted"].max())) * 1.05
    fig.add_trace(
        go.Scatter(
            x=holdout_df["actual"],
            y=holdout_df["predicted"],
            mode="markers",
            name="Holdout Days",
            marker=dict(size=8, color=t["primary_light"], opacity=0.78, line=dict(color=t["primary"], width=1)),
            hovertemplate=f"Actual: {currency}%{{x:,.0f}}<br>Predicted: {currency}%{{y:,.0f}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode="lines",
            name="Ideal Fit (y = x)",
            line=dict(color=t["forecast"], width=2, dash="dash"),
        )
    )
    fig = apply_plotly_theme(fig, mode, height=340, title="Holdout Parity: Actual vs Predicted")
    fig.update_layout(xaxis_title=f"Actual ({currency})", yaxis_title=f"Predicted ({currency})")
    return fig


def cluster_pca_scatter(rfm_df: pd.DataFrame, explained_var: float, mode: str = "light", currency: str = "$") -> go.Figure:
    """2D PCA scatter plot visualizing K-Means customer personas."""
    t = get_theme(mode)
    fig = px.scatter(
        rfm_df,
        x="pca_1",
        y="pca_2",
        color="persona",
        size="monetary",
        hover_name="customer_name",
        hover_data={
            "recency": True,
            "frequency": True,
            "monetary": ":,.0f",
            "customer_segment": True,
            "pca_1": False,
            "pca_2": False,
        },
        color_discrete_sequence=t["chart_sequence"],
        size_max=22,
    )
    fig = apply_plotly_theme(
        fig,
        mode,
        height=400,
        title=f"K-Means Customer Clusters (PCA 2D · {explained_var:.1f}% Variance Explained)",
    )
    fig.update_layout(xaxis_title="Principal Component 1", yaxis_title="Principal Component 2")
    return fig


def elbow_silhouette_chart(elbow_df: pd.DataFrame, mode: str = "light") -> go.Figure:
    """Dual-axis chart displaying Elbow inertia and Silhouette score across K values."""
    t = get_theme(mode)
    fig = go.Figure()
    if elbow_df.empty:
        return apply_plotly_theme(fig, mode, title="Optimal K Analysis")

    fig.add_trace(
        go.Scatter(
            x=elbow_df["k"],
            y=elbow_df["inertia"],
            name="Inertia (Elbow)",
            mode="lines+markers",
            line=dict(color=t["primary"], width=2.5),
            marker=dict(size=7),
            yaxis="y1",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=elbow_df["k"],
            y=elbow_df["silhouette"],
            name="Silhouette Score",
            mode="lines+markers",
            line=dict(color=t["success"], width=2.5, dash="dash"),
            marker=dict(size=7),
            yaxis="y2",
        )
    )
    fig = apply_plotly_theme(fig, mode, height=340, title="Cluster Selection: Elbow Method & Silhouette Score")
    fig.update_layout(
        xaxis=dict(title="Number of Clusters (K)", dtick=1),
        yaxis=dict(title="Inertia", gridcolor=t["grid"]),
        yaxis2=dict(title="Silhouette Score", overlaying="y", side="right", showgrid=False),
    )
    return fig
