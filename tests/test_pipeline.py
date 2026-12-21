"""End-to-end automated verification script for PulseBI core modules."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path
import pandas as pd

from src.analytics import (
    category_region_pivot,
    compute_kpis,
    compute_rfm,
    daily_sales_series,
    filter_dataframe,
    grouped_summary,
    month_dow_heatmap_data,
    monthly_sales_summary,
    top_products,
    yearly_sales_summary,
)
from src.charts import (
    actual_vs_predicted_scatter,
    category_donut_chart,
    cluster_pca_scatter,
    daily_performance_chart,
    elbow_silhouette_chart,
    forecast_timeline_chart,
    heatmap_chart,
    horizontal_top_bar_chart,
    monthly_revenue_profit_chart,
    payment_method_pie_chart,
    region_treemap_chart,
    revenue_vs_profit_grouped_bar,
    scatter_profit_matrix,
    yearly_sales_chart,
)
from src.data_generator import generate_sample_sales_data
from src.data_manager import (
    auto_detect_columns,
    clean_dataset,
    generate_data_quality_report,
    read_uploaded_file,
    standardize_dataframe,
)
from src.database import delete_dataset, list_datasets, load_dataset, save_dataset
from src.exporter import (
    dataframe_to_csv_bytes,
    dataframe_to_excel_bytes,
    generate_pdf_report,
    kpis_to_csv_bytes,
    kpis_to_json_bytes,
    plotly_fig_to_html_bytes,
)
from src.insights import generate_business_insights
from src.ml_models import (
    forecast_sales,
    identify_high_performing_categories,
    segment_customers_kmeans,
)


def run_tests() -> None:
    print("1. Generating realistic sample sales dataset...")
    df = generate_sample_sales_data()
    assert not df.empty and len(df) > 2000, f"Unexpected sample size: {len(df)}"
    print(f"   OK -> {len(df):,} rows, {len(df.columns)} columns, "
          f"{df['order_date'].min().date()} to {df['order_date'].max().date()}")

    print("2. Testing interactive filters & KPI calculations...")
    filt = filter_dataframe(df, regions=["North", "West"])
    kpis = compute_kpis(filt, df)
    assert kpis["total_sales"] > 0 and kpis["total_orders"] > 0
    assert kpis["sales_growth_pct"] is not None
    print(f"   OK -> Sales=${kpis['total_sales']:,.0f}, Profit=${kpis['total_profit']:,.0f}, "
          f"Margin={kpis['profit_margin']:.1f}%, Growth={kpis['sales_growth_pct']:+.1f}% ({kpis['growth_label']})")

    print("3. Testing aggregations & pivots...")
    monthly = monthly_sales_summary(df)
    yearly = yearly_sales_summary(df)
    daily = daily_sales_series(df)
    cat_sum = grouped_summary(df, "category")
    reg_sum = grouped_summary(df, "region")
    pay_sum = grouped_summary(df, "payment_method")
    top_p = top_products(df, "profit", n=10)
    rfm = compute_rfm(df)
    piv_cr = category_region_pivot(df)
    piv_dm = month_dow_heatmap_data(df)
    assert not monthly.empty and not yearly.empty and not daily.empty and len(top_p) == 10
    print(f"   OK -> {len(monthly)} months, {len(yearly)} years, {len(rfm)} unique customers")

    print("4. Testing ML Forecasting (Ridge, Random Forest, Gradient Boosting)...")
    fc = forecast_sales(df, horizon_days=30, target_col="sales", model_choice="Auto (Best R²)")
    assert fc["error"] is None, fc.get("error")
    assert len(fc["future_df"]) == 30
    print(f"   OK -> Best model: {fc['selected_model']} | "
          f"MAE=${fc['metrics']['MAE']:,.0f} | RMSE=${fc['metrics']['RMSE']:,.0f} | "
          f"R²={fc['metrics']['R²']:.4f} | Weekly R²={fc['weekly_r2']} | "
          f"Next 30d=${fc['predicted_total']:,.0f}")

    print("5. Testing K-Means RFM clustering & Category scoring...")
    km = segment_customers_kmeans(df, n_clusters=4)
    assert km["error"] is None, km.get("error")
    assert len(km["cluster_summary"]) == 4
    cat_scored = identify_high_performing_categories(df)
    assert not cat_scored.empty
    print(f"   OK -> Silhouette={km['silhouette_score']:.3f}, "
          f"PCA Var={km['explained_variance_pct']:.1f}%, Top Cat={cat_scored.iloc[0]['category']}")

    print("6. Testing automated business insights...")
    insights = generate_business_insights(df, df, currency="$")
    assert len(insights["highlights"]) >= 4 and len(insights["recommendations"]) >= 2
    print(f"   OK -> {len(insights['highlights'])} highlights, "
          f"{len(insights['recommendations'])} recommendations, {len(insights['patterns'])} patterns")

    print("7. Testing all Plotly charts (Light & Dark modes)...")
    for mode in ("light", "dark"):
        figs = [
            monthly_revenue_profit_chart(monthly, mode),
            yearly_sales_chart(yearly, mode),
            daily_performance_chart(daily, mode),
            category_donut_chart(cat_sum, mode),
            revenue_vs_profit_grouped_bar(reg_sum, "region", "Reg", mode),
            horizontal_top_bar_chart(top_p, "product_name", "profit", "Top", mode),
            payment_method_pie_chart(pay_sum, mode),
            heatmap_chart(piv_cr, "CR", mode),
            heatmap_chart(piv_dm, "DM", mode),
            region_treemap_chart(df, mode),
            scatter_profit_matrix(top_p, mode),
            forecast_timeline_chart(fc, 120, mode),
            actual_vs_predicted_scatter(fc["holdout_df"], mode),
            cluster_pca_scatter(km["rfm_clustered"], km["explained_variance_pct"], mode),
            elbow_silhouette_chart(km["elbow_df"], mode),
        ]
        assert len(figs) == 15
    html_bytes = plotly_fig_to_html_bytes(figs[0])
    assert len(html_bytes) > 500
    print(f"   OK -> All 15 charts rendered in both Light & Dark themes (HTML export: {len(html_bytes):,} bytes)")

    print("8. Testing CSV/Excel upload, auto-detection, cleaning & quality report...")
    messy = pd.DataFrame({
        "Invoice Date": ["2025-01-01", "2025-01-02", "2025-01-02", "invalid"],
        "Item": ["Widget A", "Widget B", "Widget B", "Widget C"],
        "Dept": ["Tech", "Tech", "Tech", None],
        "Zone": ["North", "South", "South", "West"],
        "Qty": [2, 3, 3, None],
        "Revenue": ["$200", "$350", "$350", "$150"],
    })
    csv_buf = io.BytesIO(messy.to_csv(index=False).encode("utf-8"))
    parsed = read_uploaded_file(csv_buf, "messy_upload.csv")
    mapping = auto_detect_columns(parsed)
    assert mapping["order_date"] == "Invoice Date" and mapping["sales"] == "Revenue"
    std = standardize_dataframe(parsed, mapping)
    cleaned, audit = clean_dataset(std)
    qr = generate_data_quality_report(cleaned)
    assert len(cleaned) == 2 and audit["duplicates_removed"] == 1 and audit["invalid_dates_removed"] == 1
    assert qr["quality_score"] >= 90
    print(f"   OK -> Auto-detected & cleaned messy CSV (4 -> {len(cleaned)} rows, Quality={qr['quality_score']})")

    print("9. Testing Excel roundtrip & SQLite persistence...")
    xlsx_bytes = dataframe_to_excel_bytes(df.head(50))
    parsed_xlsx = read_uploaded_file(io.BytesIO(xlsx_bytes), "sample.xlsx")
    assert len(parsed_xlsx) == 50

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_db = Path(tmpdir) / "test.db"
        save_dataset(df.head(200), "Test Sales", db_path=tmp_db)
        listed = list_datasets(db_path=tmp_db)
        assert len(listed) == 1
        loaded = load_dataset("Test Sales", db_path=tmp_db)
        assert len(loaded) == 200
        assert delete_dataset("Test Sales", db_path=tmp_db) is True
    print("   OK -> Excel (.xlsx) & SQLite save/list/load/delete verified")

    print("10. Testing CSV/JSON/PDF Executive Report exports...")
    assert len(dataframe_to_csv_bytes(df.head(100))) > 100
    assert len(kpis_to_csv_bytes(kpis)) > 50
    assert len(kpis_to_json_bytes(kpis)) > 50
    pdf_bytes = generate_pdf_report(df, full_df=df, insights=insights, forecast_res=fc, currency="$")
    assert pdf_bytes[:4] == b"%PDF" and len(pdf_bytes) > 20_000
    print(f"   OK -> Generated valid executive PDF report ({len(pdf_bytes):,} bytes)")

    print("\nALL 10 END-TO-END CHECKS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_tests()
