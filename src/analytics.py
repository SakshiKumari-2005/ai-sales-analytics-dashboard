"""Pure Pandas/NumPy KPI calculations and analytical aggregations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def filter_dataframe(
    df: pd.DataFrame,
    date_range: tuple | None = None,
    categories: list[str] | None = None,
    regions: list[str] | None = None,
    segments: list[str] | None = None,
    payment_methods: list[str] | None = None,
) -> pd.DataFrame:
    """Apply interactive sidebar filters dynamically without mutating the source DataFrame."""
    if df is None or df.empty:
        return pd.DataFrame(columns=df.columns if df is not None else [])

    mask = pd.Series(True, index=df.index)

    if date_range and len(date_range) == 2 and "order_date" in df.columns:
        start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        mask &= (df["order_date"] >= start_dt) & (df["order_date"] <= end_dt)

    if categories and "category" in df.columns:
        mask &= df["category"].isin(categories)
    if regions and "region" in df.columns:
        mask &= df["region"].isin(regions)
    if segments and "customer_segment" in df.columns:
        mask &= df["customer_segment"].isin(segments)
    if payment_methods and "payment_method" in df.columns:
        mask &= df["payment_method"].isin(payment_methods)

    return df.loc[mask].copy()


def _compute_growth_pct(current_val: float, previous_val: float) -> float | None:
    if previous_val is None or np.isnan(previous_val) or abs(previous_val) < 1e-9:
        return None
    return ((current_val - previous_val) / abs(previous_val)) * 100.0


def compute_kpis(
    filtered_df: pd.DataFrame,
    full_df: pd.DataFrame | None = None,
) -> dict:
    """Compute all 7 core dashboard KPIs plus period-over-period growth deltas."""
    if filtered_df is None or filtered_df.empty:
        return {
            "total_sales": 0.0,
            "total_profit": 0.0,
            "total_orders": 0,
            "total_customers": 0,
            "total_units": 0,
            "avg_order_value": 0.0,
            "profit_margin": 0.0,
            "sales_growth_pct": None,
            "profit_growth_pct": None,
            "orders_growth_pct": None,
            "customers_growth_pct": None,
            "growth_label": "No data",
        }

    total_sales = float(filtered_df["sales"].sum())
    total_profit = float(filtered_df["profit"].sum())
    total_orders = int(filtered_df["order_id"].nunique())
    total_customers = int(filtered_df["customer_id"].nunique())
    total_units = int(filtered_df["quantity"].sum()) if "quantity" in filtered_df.columns else total_orders
    avg_order_value = total_sales / total_orders if total_orders > 0 else 0.0
    profit_margin = (total_profit / total_sales * 100.0) if total_sales > 0 else 0.0

    sales_growth = None
    profit_growth = None
    orders_growth = None
    customers_growth = None
    growth_label = "vs prior period"

    # Compute growth strictly from dates: prefer preceding equal-length window in full_df
    if "order_date" in filtered_df.columns and filtered_df["order_date"].notna().any():
        min_dt = filtered_df["order_date"].min()
        max_dt = filtered_df["order_date"].max()
        span_days = (max_dt - min_dt).days + 1

        if full_df is not None and not full_df.empty and span_days >= 1:
            prev_end = min_dt - pd.Timedelta(days=1)
            prev_start = prev_end - pd.Timedelta(days=span_days - 1)
            prev_df = full_df[(full_df["order_date"] >= prev_start) & (full_df["order_date"] <= prev_end)]

            # Keep non-date dimension overlap consistent when possible
            for col in ("category", "region", "customer_segment", "payment_method"):
                if col in filtered_df.columns and col in full_df.columns:
                    if filtered_df[col].nunique() < full_df[col].nunique():
                        prev_df = prev_df[prev_df[col].isin(filtered_df[col].unique())]

            if not prev_df.empty:
                sales_growth = _compute_growth_pct(total_sales, float(prev_df["sales"].sum()))
                profit_growth = _compute_growth_pct(total_profit, float(prev_df["profit"].sum()))
                orders_growth = _compute_growth_pct(total_orders, float(prev_df["order_id"].nunique()))
                customers_growth = _compute_growth_pct(total_customers, float(prev_df["customer_id"].nunique()))
                growth_label = f"vs prior {span_days}d"

        # Fallback: split the currently selected range into first half vs second half
        if sales_growth is None and span_days >= 2:
            mid_dt = min_dt + pd.Timedelta(days=span_days // 2)
            first_half = filtered_df[filtered_df["order_date"] < mid_dt]
            second_half = filtered_df[filtered_df["order_date"] >= mid_dt]
            if not first_half.empty and not second_half.empty:
                sales_growth = _compute_growth_pct(
                    float(second_half["sales"].sum()), float(first_half["sales"].sum())
                )
                profit_growth = _compute_growth_pct(
                    float(second_half["profit"].sum()), float(first_half["profit"].sum())
                )
                orders_growth = _compute_growth_pct(
                    float(second_half["order_id"].nunique()), float(first_half["order_id"].nunique())
                )
                customers_growth = _compute_growth_pct(
                    float(second_half["customer_id"].nunique()), float(first_half["customer_id"].nunique())
                )
                growth_label = "2nd half vs 1st half"

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_units": total_units,
        "avg_order_value": avg_order_value,
        "profit_margin": profit_margin,
        "sales_growth_pct": sales_growth,
        "profit_growth_pct": profit_growth,
        "orders_growth_pct": orders_growth,
        "customers_growth_pct": customers_growth,
        "growth_label": growth_label,
    }


def monthly_sales_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, orders, units, and MoM growth by calendar month."""
    if df.empty:
        return pd.DataFrame()
    temp = df.copy()
    temp["year_month"] = temp["order_date"].dt.to_period("M").dt.to_timestamp()
    agg = (
        temp.groupby("year_month", as_index=False)
        .agg(
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
        )
        .sort_values("year_month")
    )
    agg["margin_pct"] = np.where(agg["sales"] > 0, agg["profit"] / agg["sales"] * 100.0, 0.0)
    agg["mom_growth_pct"] = agg["sales"].pct_change() * 100.0
    agg["month_label"] = agg["year_month"].dt.strftime("%b %Y")
    return agg


def yearly_sales_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, orders, and YoY growth by calendar year."""
    if df.empty:
        return pd.DataFrame()
    temp = df.copy()
    temp["year"] = temp["order_date"].dt.year
    agg = (
        temp.groupby("year", as_index=False)
        .agg(
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
        )
        .sort_values("year")
    )
    agg["margin_pct"] = np.where(agg["sales"] > 0, agg["profit"] / agg["sales"] * 100.0, 0.0)
    agg["yoy_growth_pct"] = agg["sales"].pct_change() * 100.0
    agg["year"] = agg["year"].astype(str)
    return agg


def daily_sales_series(df: pd.DataFrame, fill_missing_days: bool = True) -> pd.DataFrame:
    """Aggregate daily sales, profit, orders, and rolling averages."""
    if df.empty:
        return pd.DataFrame()
    temp = df.copy()
    temp["date"] = pd.to_datetime(temp["order_date"], errors="coerce").dt.normalize()
    daily = (
        temp.groupby("date", as_index=False)
        .agg(
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
        )
        .sort_values("date")
    )
    if fill_missing_days and len(daily) > 1:
        full_idx = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
        daily = daily.set_index("date").reindex(full_idx, fill_value=0).reset_index()
        daily = daily.rename(columns={"index": "date"})
    daily["ma_7"] = daily["sales"].rolling(7, min_periods=1).mean()
    daily["ma_30"] = daily["sales"].rolling(30, min_periods=1).mean()
    return daily


def grouped_summary(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Flexible aggregation helper for category, region, city, product, segment, payment."""
    if df.empty or group_col not in df.columns:
        return pd.DataFrame()
    agg = (
        df.groupby(group_col, as_index=False)
        .agg(
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            cost=("cost", "sum") if "cost" in df.columns else ("sales", lambda s: 0.0),
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
            avg_discount=("discount", "mean") if "discount" in df.columns else ("sales", lambda s: 0.0),
        )
        .sort_values("sales", ascending=False)
    )
    agg["margin_pct"] = np.where(agg["sales"] > 0, agg["profit"] / agg["sales"] * 100.0, 0.0)
    agg["aov"] = np.where(agg["orders"] > 0, agg["sales"] / agg["orders"], 0.0)
    total_sales = agg["sales"].sum()
    agg["sales_share_pct"] = np.where(total_sales > 0, agg["sales"] / total_sales * 100.0, 0.0)
    return agg


def top_products(df: pd.DataFrame, metric: str = "sales", n: int = 10, ascending: bool = False) -> pd.DataFrame:
    """Return top (or bottom) N products ranked by revenue, profit, units, or margin."""
    if df.empty:
        return pd.DataFrame()
    prod = (
        df.groupby(["product_name", "category", "sub_category"], as_index=False)
        .agg(
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            units=("quantity", "sum"),
            orders=("order_id", "nunique"),
            avg_discount=("discount", "mean"),
        )
    )
    prod["margin_pct"] = np.where(prod["sales"] > 0, prod["profit"] / prod["sales"] * 100.0, 0.0)
    sort_col = metric if metric in prod.columns else "sales"
    return prod.sort_values(sort_col, ascending=ascending).head(n).reset_index(drop=True)


def compute_rfm(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Recency, Frequency, Monetary (RFM) customer table."""
    if df.empty:
        return pd.DataFrame()
    snapshot_date = df["order_date"].max() + pd.Timedelta(days=1)
    rfm = (
        df.groupby(["customer_id", "customer_name", "customer_segment", "region"], as_index=False)
        .agg(
            last_purchase=("order_date", "max"),
            first_purchase=("order_date", "min"),
            frequency=("order_id", "nunique"),
            monetary=("sales", "sum"),
            total_profit=("profit", "sum"),
            total_units=("quantity", "sum"),
            avg_discount=("discount", "mean"),
        )
    )
    rfm["recency"] = (snapshot_date - rfm["last_purchase"]).dt.days.astype(int)
    rfm["avg_order_value"] = np.where(rfm["frequency"] > 0, rfm["monetary"] / rfm["frequency"], 0.0)
    rfm["tenure_days"] = (snapshot_date - rfm["first_purchase"]).dt.days.astype(int)
    return rfm.sort_values("monetary", ascending=False).reset_index(drop=True)


def category_region_pivot(df: pd.DataFrame, value_col: str = "sales") -> pd.DataFrame:
    """Create a Category × Region pivot table for heatmaps."""
    if df.empty:
        return pd.DataFrame()
    return df.pivot_table(
        index="category",
        columns="region",
        values=value_col,
        aggfunc="sum",
        fill_value=0.0,
    )


def month_dow_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """Create a Day-of-Week × Month average daily sales matrix."""
    if df.empty:
        return pd.DataFrame()
    temp = df.copy()
    temp["day_name"] = temp["order_date"].dt.day_name()
    temp["month_name"] = temp["order_date"].dt.strftime("%b")
    temp["month_num"] = temp["order_date"].dt.month
    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    present_months = [m for m in month_order if m in temp["month_name"].unique()]
    pivot = temp.pivot_table(
        index="day_name",
        columns="month_name",
        values="sales",
        aggfunc="sum",
        fill_value=0.0,
    )
    pivot = pivot.reindex([d for d in dow_order if d in pivot.index])
    return pivot[[m for m in present_months if m in pivot.columns]]


def format_currency(value: float, symbol: str = "$", compact: bool = False) -> str:
    """Format monetary values cleanly."""
    if value is None or np.isnan(value):
        return f"{symbol}0"
    sign = "-" if value < 0 else ""
    abs_val = abs(value)
    if compact:
        if abs_val >= 1_000_000:
            return f"{sign}{symbol}{abs_val / 1_000_000:.2f}M"
        if abs_val >= 1_000:
            return f"{sign}{symbol}{abs_val / 1_000:.1f}K"
    return f"{sign}{symbol}{abs_val:,.0f}" if abs_val >= 100 else f"{sign}{symbol}{abs_val:,.2f}"


def format_number(value: float | int, compact: bool = False) -> str:
    if value is None or np.isnan(value):
        return "0"
    abs_val = abs(value)
    if compact and abs_val >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if compact and abs_val >= 10_000:
        return f"{value / 1_000:.1f}K"
    return f"{int(round(value)):,}"
