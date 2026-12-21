"""Machine Learning & Predictive Analytics powered by Scikit-learn."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from src.analytics import compute_rfm, daily_sales_series, grouped_summary


def _build_time_features(dates: pd.Series, origin_date: pd.Timestamp) -> pd.DataFrame:
    """Create calendar, cyclical Fourier, and trend features for time-series regression.

    Using pure calendar + trend + Fourier seasonality features allows multi-step
    direct forecasting (30+ days ahead) without error compounding from lags.
    """
    dt = pd.to_datetime(dates)
    t = (dt - origin_date).dt.days.astype(float)
    doy = dt.dt.dayofyear.astype(float)
    dow = dt.dt.dayofweek.astype(float)
    month = dt.dt.month.astype(float)

    feats = pd.DataFrame(
        {
            "t": t,
            "dow": dow,
            "is_weekend": (dow >= 5).astype(float),
            "day_of_month": dt.dt.day.astype(float),
            "month": month,
            "quarter": dt.dt.quarter.astype(float),
            "sin_dow": np.sin(2.0 * np.pi * dow / 7.0),
            "cos_dow": np.cos(2.0 * np.pi * dow / 7.0),
            "sin_doy_1": np.sin(2.0 * np.pi * doy / 365.25),
            "cos_doy_1": np.cos(2.0 * np.pi * doy / 365.25),
            "sin_doy_2": np.sin(4.0 * np.pi * doy / 365.25),
            "cos_doy_2": np.cos(4.0 * np.pi * doy / 365.25),
            "sin_dom": np.sin(2.0 * np.pi * dt.dt.day.astype(float) / 30.44),
            "cos_dom": np.cos(2.0 * np.pi * dt.dt.day.astype(float) / 30.44),
        },
        index=dates.index,
    )
    return feats


def _get_candidate_models() -> dict:
    return {
        "Ridge Regression": Ridge(alpha=5.0),
        "Random Forest": RandomForestRegressor(
            n_estimators=180,
            max_depth=10,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=140,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.85,
            random_state=42,
        ),
    }


def forecast_sales(
    df: pd.DataFrame,
    horizon_days: int = 30,
    target_col: str = "sales",
    model_choice: str = "Auto (Best R²)",
    holdout_ratio: float = 0.2,
) -> dict:
    """Train and evaluate Scikit-learn models to forecast daily sales/profit.

    Splits chronologically (never randomly) to prevent data leakage.
    Returns evaluation metrics (MAE, RMSE, R²), model leaderboard,
    actual vs predicted holdout series, and future forecast with 90% prediction band.
    """
    if df is None or df.empty:
        return {"error": "No data available for forecasting."}

    daily = daily_sales_series(df, fill_missing_days=True)
    if len(daily) < 28:
        return {
            "error": (
                f"Need at least 28 days of history for reliable ML forecasting "
                f"(currently {len(daily)} days)."
            )
        }

    if target_col not in daily.columns:
        target_col = "sales"

    # Optionally smooth extreme single-day spikes? Keep raw daily for honest evaluation!
    daily = daily.sort_values("date").reset_index(drop=True)
    origin_date = daily["date"].min()
    X_all = _build_time_features(daily["date"], origin_date)
    y_all = daily[target_col].astype(float).values

    # Chronological train/test split
    test_size = max(7, min(90, int(len(daily) * holdout_ratio)))
    split_idx = len(daily) - test_size
    if split_idx < 14:
        split_idx = len(daily) - 7

    X_train, X_test = X_all.iloc[:split_idx], X_all.iloc[split_idx:]
    y_train, y_test = y_all[:split_idx], y_all[split_idx:]
    test_dates = daily["date"].iloc[split_idx:].reset_index(drop=True)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models = _get_candidate_models()
    leaderboard = []
    fitted_preds = {}

    for name, model in models.items():
        if name == "Ridge Regression":
            model.fit(X_train_scaled, y_train)
            preds = np.clip(model.predict(X_test_scaled), 0, None)
        else:
            model.fit(X_train, y_train)
            preds = np.clip(model.predict(X_test), 0, None)

        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds)) if np.std(y_test) > 1e-9 else 0.0
        # Safe MAPE (ignoring zero-sales days)
        nz_mask = y_test > 1e-6
        mape = float(np.mean(np.abs((y_test[nz_mask] - preds[nz_mask]) / y_test[nz_mask])) * 100.0) if nz_mask.any() else 0.0

        leaderboard.append(
            {
                "Model": name,
                "MAE": round(mae, 2),
                "RMSE": round(rmse, 2),
                "R²": round(r2, 4),
                "MAPE %": round(mape, 1),
            }
        )
        fitted_preds[name] = preds

    leaderboard_df = pd.DataFrame(leaderboard).sort_values("RMSE", ascending=True).reset_index(drop=True)

    # Select winning or user-requested model
    if model_choice in models:
        selected_name = model_choice
    else:
        selected_name = leaderboard_df.iloc[0]["Model"]

    selected_metrics = leaderboard_df.loc[leaderboard_df["Model"] == selected_name].iloc[0].to_dict()
    holdout_df = pd.DataFrame(
        {
            "date": test_dates,
            "actual": y_test,
            "predicted": fitted_preds[selected_name],
        }
    )

    # Residual std used for symmetric empirical ~90% forecast interval
    residuals = y_test - fitted_preds[selected_name]
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else float(np.std(y_all) * 0.15)
    interval_width = 1.645 * resid_std

    # Refit selected model on 100% of historical data to produce final future forecast
    final_model = _get_candidate_models()[selected_name]
    last_date = daily["date"].max()
    future_dates = pd.Series(pd.date_range(start=last_date + pd.Timedelta(days=1), periods=horizon_days, freq="D"))
    X_future = _build_time_features(future_dates, origin_date)

    if selected_name == "Ridge Regression":
        full_scaler = StandardScaler()
        X_all_s = full_scaler.fit_transform(X_all)
        X_future_s = full_scaler.transform(X_future)
        final_model.fit(X_all_s, y_all)
        future_preds = np.clip(final_model.predict(X_future_s), 0, None)
        # In-sample fit on recent history for context
        hist_fitted = np.clip(final_model.predict(X_all_s), 0, None)
    else:
        final_model.fit(X_all, y_all)
        future_preds = np.clip(final_model.predict(X_future), 0, None)
        hist_fitted = np.clip(final_model.predict(X_all), 0, None)

    # Grow uncertainty gently across horizon days
    horizon_scale = 1.0 + 0.012 * np.arange(horizon_days)
    future_df = pd.DataFrame(
        {
            "date": future_dates,
            "predicted": np.round(future_preds, 2),
            "lower_bound": np.round(np.clip(future_preds - interval_width * horizon_scale, 0, None), 2),
            "upper_bound": np.round(future_preds + interval_width * horizon_scale, 2),
        }
    )

    history_df = pd.DataFrame(
        {
            "date": daily["date"],
            "actual": y_all,
            "fitted": np.round(hist_fitted, 2),
        }
    )

    # Compare predicted next-N-day revenue vs most recent N-day actual revenue
    recent_actual_total = float(daily[target_col].tail(horizon_days).sum())
    predicted_total = float(future_df["predicted"].sum())
    projected_change_pct = (
        (predicted_total - recent_actual_total) / recent_actual_total * 100.0
        if recent_actual_total > 0
        else 0.0
    )

    # Weekly-level R² summary (useful to explain daily noise vs aggregated accuracy)
    wk_df = holdout_df.copy()
    wk_df["week"] = wk_df["date"].dt.to_period("W").dt.to_timestamp()
    wk_agg = wk_df.groupby("week", as_index=False)[["actual", "predicted"]].sum()
    weekly_r2 = float(r2_score(wk_agg["actual"], wk_agg["predicted"])) if len(wk_agg) >= 3 and np.std(wk_agg["actual"]) > 1e-9 else None

    # Feature importance if tree-based
    feature_importance = pd.DataFrame()
    if hasattr(final_model, "feature_importances_"):
        feature_importance = (
            pd.DataFrame({"Feature": X_all.columns, "Importance": final_model.feature_importances_})
            .sort_values("Importance", ascending=False)
            .reset_index(drop=True)
        )
    elif hasattr(final_model, "coef_"):
        feature_importance = (
            pd.DataFrame({"Feature": X_all.columns, "Importance": np.abs(final_model.coef_)})
            .sort_values("Importance", ascending=False)
            .reset_index(drop=True)
        )

    return {
        "error": None,
        "selected_model": selected_name,
        "metrics": selected_metrics,
        "weekly_r2": round(weekly_r2, 4) if weekly_r2 is not None else None,
        "leaderboard": leaderboard_df,
        "history_df": history_df,
        "holdout_df": holdout_df,
        "future_df": future_df,
        "predicted_total": predicted_total,
        "recent_actual_total": recent_actual_total,
        "projected_change_pct": projected_change_pct,
        "avg_daily_forecast": predicted_total / max(horizon_days, 1),
        "horizon_days": horizon_days,
        "target_col": target_col,
        "feature_importance": feature_importance,
    }


def segment_customers_kmeans(
    df: pd.DataFrame,
    n_clusters: int = 4,
) -> dict:
    """Cluster customers using K-Means on standardized RFM features.

    Automatically assigns meaningful business persona names based on cluster centroids
    (Champions, Loyal High-Value, Potential Growth, At-Risk / Hibernating).
    """
    rfm = compute_rfm(df)
    if len(rfm) < max(4, n_clusters + 1):
        return {"error": f"Need at least {max(4, n_clusters + 1)} unique customers for K-Means clustering."}

    # Log-transform skewed Frequency & Monetary to improve cluster separation
    feat_df = pd.DataFrame(
        {
            "recency": rfm["recency"].astype(float),
            "frequency": np.log1p(rfm["frequency"].astype(float)),
            "monetary": np.log1p(np.clip(rfm["monetary"].astype(float), 0, None)),
        }
    )

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(feat_df)

    # Compute Elbow inertia + Silhouette scores for k = 2..min(7, n-1)
    max_k = min(7, len(rfm) - 1)
    elbow_rows = []
    for k in range(2, max_k + 1):
        km_tmp = KMeans(n_clusters=k, n_init=12, random_state=42)
        labels_tmp = km_tmp.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels_tmp)) if len(set(labels_tmp)) > 1 else 0.0
        elbow_rows.append({"k": k, "inertia": float(km_tmp.inertia_), "silhouette": round(sil, 4)})
    elbow_df = pd.DataFrame(elbow_rows)

    # Fit requested K-Means model
    km = KMeans(n_clusters=n_clusters, n_init=15, random_state=42)
    rfm["cluster"] = km.fit_predict(X_scaled)
    sil_score = float(silhouette_score(X_scaled, rfm["cluster"])) if rfm["cluster"].nunique() > 1 else 0.0

    # Assign descriptive business labels based on composite RFM score (higher M/F, lower R)
    cluster_stats = (
        rfm.groupby("cluster", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
            total_profit=("total_profit", "sum"),
            avg_aov=("avg_order_value", "mean"),
        )
    )
    # Normalize rank score
    r_score = 1.0 - (cluster_stats["avg_recency"] - cluster_stats["avg_recency"].min()) / (
        cluster_stats["avg_recency"].max() - cluster_stats["avg_recency"].min() + 1e-9
    )
    f_score = (cluster_stats["avg_frequency"] - cluster_stats["avg_frequency"].min()) / (
        cluster_stats["avg_frequency"].max() - cluster_stats["avg_frequency"].min() + 1e-9
    )
    m_score = (cluster_stats["avg_monetary"] - cluster_stats["avg_monetary"].min()) / (
        cluster_stats["avg_monetary"].max() - cluster_stats["avg_monetary"].min() + 1e-9
    )
    cluster_stats["value_score"] = r_score * 0.30 + f_score * 0.30 + m_score * 0.40
    cluster_stats = cluster_stats.sort_values("value_score", ascending=False).reset_index(drop=True)

    persona_pool = {
        2: ["High-Value Champions", "At-Risk / Low Activity"],
        3: ["Champions", "Core Loyalists", "At-Risk Customers"],
        4: ["Champions", "Loyal Customers", "Promising / Regular", "At-Risk / Dormant"],
        5: ["VIP Champions", "Loyal High-Value", "Growth Potential", "Need Attention", "Hibernating"],
        6: ["VIP Champions", "Loyal High-Value", "Frequent Shoppers", "Growth Potential", "At-Risk", "Hibernating"],
    }
    names = persona_pool.get(n_clusters, [f"Cluster {i + 1}" for i in range(n_clusters)])
    label_map = {int(row["cluster"]): names[i] for i, row in cluster_stats.iterrows()}
    cluster_stats["persona"] = cluster_stats["cluster"].map(label_map)
    rfm["persona"] = rfm["cluster"].map(label_map)

    # 2D PCA projection for crisp scatter visualization
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X_scaled)
    rfm["pca_1"] = coords[:, 0]
    rfm["pca_2"] = coords[:, 1]
    explained_var = float(pca.explained_variance_ratio_.sum() * 100.0)

    return {
        "error": None,
        "rfm_clustered": rfm,
        "cluster_summary": cluster_stats.drop(columns=["value_score"]),
        "silhouette_score": round(sil_score, 4),
        "elbow_df": elbow_df,
        "explained_variance_pct": round(explained_var, 1),
        "n_clusters": n_clusters,
    }


def identify_high_performing_categories(df: pd.DataFrame) -> pd.DataFrame:
    """Rank product categories using a composite data-driven performance score (0-100)."""
    cat_df = grouped_summary(df, "category")
    if cat_df.empty:
        return pd.DataFrame()

    # Calculate half-period growth per category
    growth_map = {}
    if "order_date" in df.columns and df["order_date"].nunique() >= 2:
        min_dt, max_dt = df["order_date"].min(), df["order_date"].max()
        mid_dt = min_dt + (max_dt - min_dt) / 2
        for cat in cat_df["category"]:
            sub = df[df["category"] == cat]
            first = float(sub[sub["order_date"] < mid_dt]["sales"].sum())
            second = float(sub[sub["order_date"] >= mid_dt]["sales"].sum())
            growth_map[cat] = ((second - first) / first * 100.0) if first > 0 else 0.0
    else:
        growth_map = {cat: 0.0 for cat in cat_df["category"]}

    cat_df["growth_pct"] = cat_df["category"].map(growth_map).round(1)

    def _norm(series: pd.Series) -> pd.Series:
        rng = series.max() - series.min()
        if rng < 1e-9:
            return pd.Series(0.5, index=series.index)
        return (series - series.min()) / rng

    score = (
        _norm(cat_df["sales"]) * 40.0
        + _norm(cat_df["margin_pct"]) * 35.0
        + _norm(cat_df["growth_pct"]) * 25.0
    )
    cat_df["performance_score"] = score.round(1)
    cat_df["tier"] = pd.cut(
        cat_df["performance_score"],
        bins=[-1, 40, 68, 101],
        labels=["Monitor", "Strong", "Star Performer"],
    ).astype(str)
    return cat_df.sort_values("performance_score", ascending=False).reset_index(drop=True)
