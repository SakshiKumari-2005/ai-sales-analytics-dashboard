"""Page 8: Dataset Management — Upload, Auto-Detect, Clean, Quality Report & SQLite."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config import CANONICAL_COLUMNS
from src.data_generator import generate_sample_sales_data
from src.data_manager import (
    auto_detect_columns,
    clean_dataset,
    generate_data_quality_report,
    read_uploaded_file,
    standardize_dataframe,
)
from src.database import delete_dataset, list_datasets, load_dataset, save_dataset
from src.exporter import dataframe_to_csv_bytes, dataframe_to_excel_bytes
from src.styling import render_kpi_card, render_page_hero, render_section_header


def render(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    theme_mode: str,
    currency: str,
    filter_summary: str,
) -> None:
    render_page_hero(
        "Dataset Management",
        "Upload CSV/Excel files, auto-detect schema, clean missing values & duplicates, review quality metrics, and save to SQLite.",
        badge_text=f"Source: {st.session_state.get('dataset_source', 'Built-in Sample')}",
    )

    tab_upload, tab_quality, tab_db = st.tabs([
        "📤 Upload & Clean Data",
        "🩺 Data Quality Report",
        "🗄️ SQLite Storage & Sample Data",
    ])

    with tab_upload:
        st.markdown("Upload any **CSV** or **Excel (`.xlsx` / `.xls`)** sales file. Columns are automatically detected and mapped.")
        uploaded = st.file_uploader(
            "Choose a sales dataset file",
            type=["csv", "xlsx", "xls"],
            key="dm_uploader",
        )

        if uploaded is not None:
            try:
                raw_df = read_uploaded_file(uploaded, uploaded.name)
                st.success(f"Loaded **{uploaded.name}** — {len(raw_df):,} rows × {len(raw_df.columns)} columns.")

                with st.expander("Preview Raw Uploaded Data (First 15 Rows)", expanded=True):
                    st.dataframe(raw_df.head(15), width='stretch')

                # Auto-detect & interactive column mapping override
                render_section_header("Automatic Column Mapping", "Review detected mappings and override any field if needed.")
                detected = auto_detect_columns(raw_df)
                options = ["— None / Auto-Derive —"] + list(raw_df.columns)
                user_mapping: dict[str, str | None] = {}

                map_cols = st.columns(3)
                for idx, canon in enumerate(CANONICAL_COLUMNS):
                    default_col = detected.get(canon)
                    default_idx = options.index(default_col) if default_col in options else 0
                    with map_cols[idx % 3]:
                        choice = st.selectbox(
                            f"{canon}",
                            options,
                            index=default_idx,
                            key=f"map_{canon}",
                        )
                        user_mapping[canon] = None if choice == options[0] else choice

                # Cleaning options
                render_section_header("Data Cleaning Options", "Automatically fix duplicates, invalid dates, missing values, and outliers.")
                cl1, cl2, cl3, cl4 = st.columns(4)
                with cl1:
                    rm_dups = st.checkbox("Remove duplicates", value=True, key="dm_rm_dups")
                with cl2:
                    drop_bad_dt = st.checkbox("Drop invalid dates", value=True, key="dm_drop_dt")
                with cl3:
                    cap_out = st.checkbox("Cap IQR outliers", value=False, key="dm_cap_out")
                with cl4:
                    miss_strat = st.selectbox(
                        "Missing values strategy",
                        ["smart", "zero_unknown", "drop"],
                        format_func=lambda x: {
                            "smart": "Fill (Median / Mode)",
                            "zero_unknown": "Fill (0 / Unknown)",
                            "drop": "Drop Rows with Nulls",
                        }[x],
                        key="dm_miss_strat",
                    )

                if st.button("✅ Apply Mapping, Clean & Load into Dashboard", type="primary", key="dm_apply"):
                    std_df = standardize_dataframe(raw_df, column_mapping=user_mapping)
                    cleaned_df, audit = clean_dataset(
                        std_df,
                        remove_duplicates=rm_dups,
                        missing_strategy=miss_strat,
                        drop_invalid_dates=drop_bad_dt,
                        cap_outliers=cap_out,
                    )
                    if cleaned_df.empty:
                        st.error("Cleaning resulted in 0 rows. Please adjust your cleaning settings or column mapping.")
                    else:
                        st.session_state["active_df"] = cleaned_df
                        st.session_state["dataset_source"] = uploaded.name
                        st.session_state["last_cleaning_audit"] = audit
                        st.session_state.pop("latest_forecast_res", None)
                        st.success(
                            f"Dataset activated! {audit['final_rows']:,} clean rows ready "
                            f"(removed {audit['duplicates_removed']} duplicates, "
                            f"{audit['invalid_dates_removed']} invalid dates, "
                            f"resolved {audit['missing_resolved']} missing cells)."
                        )
                        st.rerun()
            except Exception as exc:
                st.error(f"Error processing file: {exc}")

        # Show audit from last cleaning operation
        if "last_cleaning_audit" in st.session_state:
            audit = st.session_state["last_cleaning_audit"]
            st.info(
                f"**Last Cleaning Summary:** {audit['initial_rows']:,} → **{audit['final_rows']:,} rows**  |  "
                f"Duplicates removed: `{audit['duplicates_removed']}`  |  "
                f"Missing cells resolved: `{audit['missing_resolved']}`  |  "
                f"Outliers capped: `{audit['outliers_capped']}`"
            )

        render_section_header("Active Dataset Cleaning & Export", "Clean the currently loaded dataset in-place or export it in CSV/Excel.")
        ac1, ac2, ac3, ac4 = st.columns(4)
        with ac1:
            if st.button("🧹 Quick-Clean Active Dataset", width='stretch', key="dm_quick_clean"):
                cleaned_df, audit = clean_dataset(full_df, remove_duplicates=True, missing_strategy="smart")
                st.session_state["active_df"] = cleaned_df
                st.session_state["last_cleaning_audit"] = audit
                st.rerun()
        with ac2:
            st.download_button(
                "📥 Download Cleaned (CSV)",
                data=dataframe_to_csv_bytes(full_df),
                file_name="cleaned_sales_dataset.csv",
                mime="text/csv",
                width='stretch',
            )
        with ac3:
            st.download_button(
                "📗 Download Cleaned (Excel)",
                data=dataframe_to_excel_bytes(full_df),
                file_name="cleaned_sales_dataset.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width='stretch',
            )
        with ac4:
            if st.button("🔄 Reset to Sample Dataset", width='stretch', key="dm_reset_sample"):
                st.session_state["active_df"] = generate_sample_sales_data(save_path=None)
                st.session_state["dataset_source"] = "Built-in Sample Dataset"
                st.session_state.pop("last_cleaning_audit", None)
                st.session_state.pop("latest_forecast_res", None)
                st.rerun()

        with st.expander("Preview Active Dataset (First 30 Rows)"):
            st.dataframe(full_df.head(30), width='stretch')

    with tab_quality:
        report = generate_data_quality_report(full_df)
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            render_kpi_card(
                "Quality Score",
                f"{report['quality_score']:.1f} / 100",
                "🛡️",
                delta_text="Excellent" if report["quality_score"] >= 95 else ("Good" if report["quality_score"] >= 80 else "Review"),
                delta_positive=True if report["quality_score"] >= 80 else False,
            )
        with q2:
            render_kpi_card(
                "Completeness",
                f"{report['completeness_pct']:.2f}%",
                "✅",
                subtext=f"{report['missing_cells']:,} missing cells",
            )
        with q3:
            render_kpi_card(
                "Duplicate Rows",
                f"{report['duplicate_rows']:,}",
                "📋",
                subtext=f"of {report['total_rows']:,} total rows",
            )
        with q4:
            render_kpi_card(
                "Date Coverage",
                f"{report['total_cols']} Columns",
                "📅",
                subtext=report["date_range"],
            )

        render_section_header("Column-Level Profiling", "Inspect missing rates, cardinality, data types, and IQR outliers.")
        st.dataframe(report["column_profile"], width='stretch', hide_index=True)

        if not report["numeric_summary"].empty:
            with st.expander("Descriptive Statistics (Numeric Columns)"):
                st.dataframe(report["numeric_summary"], width='stretch')

    with tab_db:
        render_section_header("SQLite Persistence", "Save cleaned datasets locally in SQLite and switch between them across sessions.")
        save_col1, save_col2 = st.columns([2.2, 1.0])
        with save_col1:
            ds_name = st.text_input(
                "Dataset Name",
                value=st.session_state.get("dataset_source", "Sales Dataset").replace(".csv", "").replace(".xlsx", ""),
                key="dm_db_name",
            )
        with save_col2:
            st.markdown("<div style='height:1.72rem'></div>", unsafe_allow_html=True)
            if st.button("💾 Save to SQLite", type="primary", width='stretch', key="dm_db_save"):
                try:
                    tbl = save_dataset(full_df, ds_name)
                    st.success(f"Saved **{ds_name}** (`{tbl}`) to SQLite database!")
                except Exception as exc:
                    st.error(f"Could not save dataset: {exc}")

        saved_df = list_datasets()
        if saved_df.empty:
            st.info("No datasets are currently saved in SQLite yet. Save the active dataset above to persist it locally.")
        else:
            st.markdown("##### Saved SQLite Datasets")
            st.dataframe(saved_df, width='stretch', hide_index=True)

            act1, act2, act3 = st.columns([2.0, 1.0, 1.0])
            with act1:
                selected_ds = st.selectbox("Select Saved Dataset", saved_df["dataset_name"].tolist(), key="dm_db_sel")
            with act2:
                st.markdown("<div style='height:1.72rem'></div>", unsafe_allow_html=True)
                if st.button("📂 Load Selected", width='stretch', key="dm_db_load"):
                    try:
                        loaded = load_dataset(selected_ds)
                        st.session_state["active_df"] = loaded
                        st.session_state["dataset_source"] = f"SQLite: {selected_ds}"
                        st.session_state.pop("latest_forecast_res", None)
                        st.success(f"Loaded **{selected_ds}** ({len(loaded):,} rows).")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Load failed: {exc}")
            with act3:
                st.markdown("<div style='height:1.72rem'></div>", unsafe_allow_html=True)
                if st.button("🗑️ Delete", width='stretch', key="dm_db_del"):
                    delete_dataset(selected_ds)
                    st.success(f"Deleted **{selected_ds}**.")
                    st.rerun()
