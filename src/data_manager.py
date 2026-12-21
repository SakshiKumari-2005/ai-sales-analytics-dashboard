"""Data loading, automatic column detection, cleaning, and data quality reporting."""

from __future__ import annotations

import io
import re
from typing import BinaryIO
import numpy as np
import pandas as pd

from src.config import CANONICAL_COLUMNS, COLUMN_SYNONYMS


def read_uploaded_file(uploaded_file: BinaryIO, filename: str) -> pd.DataFrame:
    """Read CSV or Excel files into a pandas DataFrame with clear error handling."""
    lower = filename.lower()
    raw_bytes = uploaded_file.read()
    buffer = io.BytesIO(raw_bytes)

    if lower.endswith(".csv"):
        for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
            try:
                buffer.seek(0)
                return pd.read_csv(buffer, encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("Unable to decode CSV file. Please save it using UTF-8 encoding.")
    if lower.endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(buffer)
        except ImportError as exc:
            raise ImportError(
                "Excel support requires the 'openpyxl' package. Run: pip install openpyxl"
            ) from exc
        except Exception as exc:
            raise ValueError(f"Could not read Excel file: {exc}") from exc
    raise ValueError("Unsupported file format. Please upload a .csv, .xlsx, or .xls file.")


def _normalize_col_name(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def auto_detect_columns(df: pd.DataFrame) -> dict[str, str | None]:
    """Automatically map uploaded columns to the dashboard's canonical schema."""
    normalized_lookup = {_normalize_col_name(c): c for c in df.columns}
    mapping: dict[str, str | None] = {}
    used_cols: set[str] = set()

    # Pass 1: exact normalized match against synonyms
    for canonical in CANONICAL_COLUMNS:
        found = None
        synonyms = [canonical] + COLUMN_SYNONYMS.get(canonical, [])
        for syn in synonyms:
            norm_syn = _normalize_col_name(syn)
            if norm_syn in normalized_lookup and normalized_lookup[norm_syn] not in used_cols:
                found = normalized_lookup[norm_syn]
                break
        mapping[canonical] = found
        if found:
            used_cols.add(found)

    # Pass 2: substring fuzzy fallback for unmapped canonical fields
    for canonical in CANONICAL_COLUMNS:
        if mapping[canonical] is not None:
            continue
        synonyms = COLUMN_SYNONYMS.get(canonical, [])
        for raw_col in df.columns:
            if raw_col in used_cols:
                continue
            norm_raw = _normalize_col_name(raw_col)
            if any(
                len(_normalize_col_name(syn)) >= 4 and _normalize_col_name(syn) in norm_raw
                for syn in synonyms
            ):
                mapping[canonical] = raw_col
                used_cols.add(raw_col)
                break

    return mapping


def standardize_dataframe(
    df: pd.DataFrame,
    column_mapping: dict[str, str | None] | None = None,
) -> pd.DataFrame:
    """Rename columns to canonical schema and safely derive missing standard fields."""
    if df is None or df.empty:
        return pd.DataFrame(columns=CANONICAL_COLUMNS)

    mapping = column_mapping or auto_detect_columns(df)
    rename_map = {
        src_col: canon_col
        for canon_col, src_col in mapping.items()
        if src_col is not None and src_col in df.columns
    }
    std = df.rename(columns=rename_map).copy()

    # Coerce types for mapped numeric/date columns
    if "order_date" in std.columns:
        std["order_date"] = pd.to_datetime(std["order_date"], errors="coerce")
    else:
        std["order_date"] = pd.date_range(end=pd.Timestamp.today().normalize(), periods=len(std), freq="D")

    for num_col in ("quantity", "unit_price", "discount", "sales", "cost", "profit"):
        if num_col in std.columns:
            cleaned = (
                std[num_col]
                .astype(str)
                .str.replace(r"[,$€£₹%\s]", "", regex=True)
            )
            std[num_col] = pd.to_numeric(cleaned, errors="coerce")

    # Derive missing financial fields where possible
    if "quantity" not in std.columns:
        std["quantity"] = 1
    if "discount" not in std.columns:
        std["discount"] = 0.0
    else:
        # Convert percentage discounts (e.g., 15 -> 0.15) if values exceed 1
        max_disc = std["discount"].dropna().max() if std["discount"].notna().any() else 0
        if max_disc > 1.0:
            std["discount"] = std["discount"] / 100.0

    if "sales" not in std.columns:
        if "unit_price" in std.columns:
            std["sales"] = (std["unit_price"] * std["quantity"] * (1.0 - std["discount"].fillna(0))).round(2)
        else:
            std["sales"] = 0.0

    if "unit_price" not in std.columns:
        qty_safe = std["quantity"].replace(0, np.nan)
        std["unit_price"] = (std["sales"] / qty_safe).fillna(std["sales"]).round(2)

    if "profit" not in std.columns:
        if "cost" in std.columns:
            std["profit"] = (std["sales"] - std["cost"]).round(2)
        else:
            # Estimate conservative 25% margin when neither profit nor cost exists in uploaded data
            std["profit"] = (std["sales"] * 0.25).round(2)

    if "cost" not in std.columns:
        std["cost"] = (std["sales"] - std["profit"]).round(2)

    # Derive missing identifiers & categorical attributes cleanly
    synthetic_cols: list[str] = []
    if "order_id" not in std.columns:
        std["order_id"] = [f"ORD-{100001 + i}" for i in range(len(std))]
        synthetic_cols.append("order_id")
    if "customer_name" not in std.columns:
        if "customer_id" in std.columns:
            std["customer_name"] = std["customer_id"].astype(str)
        else:
            std["customer_name"] = [f"Customer {i + 1}" for i in range(len(std))]
            synthetic_cols.append("customer_name")
    if "customer_id" not in std.columns:
        std["customer_id"] = std["customer_name"].astype(str)
        synthetic_cols.append("customer_id")

    defaults = {
        "customer_segment": "General",
        "product_name": "Unspecified Product",
        "category": "Uncategorized",
        "sub_category": "General",
        "region": "Unknown",
        "city": "Unknown",
        "payment_method": "Unspecified",
    }
    for col, fallback in defaults.items():
        if col not in std.columns:
            std[col] = fallback

    # Keep canonical columns first, preserve any extra columns from uploaded files
    ordered_cols = [c for c in CANONICAL_COLUMNS if c in std.columns]
    extra_cols = [c for c in std.columns if c not in ordered_cols]
    result = std[ordered_cols + extra_cols]
    result.attrs["synthetic_cols"] = synthetic_cols
    return result


def generate_data_quality_report(df: pd.DataFrame) -> dict:
    """Compute a comprehensive data quality profile for any DataFrame."""
    total_rows = int(len(df))
    total_cols = int(len(df.columns))
    total_cells = max(total_rows * total_cols, 1)
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    completeness_pct = round(100.0 * (1.0 - missing_cells / total_cells), 2)

    col_summary = []
    for col in df.columns:
        null_cnt = int(df[col].isna().sum())
        null_pct = round(100.0 * null_cnt / max(total_rows, 1), 2)
        unique_cnt = int(df[col].nunique(dropna=True))
        outlier_cnt = 0
        if pd.api.types.is_numeric_dtype(df[col]) and df[col].notna().sum() >= 10:
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr
                outlier_cnt = int(((df[col] < lower) | (df[col] > upper)).sum())

        col_summary.append(
            {
                "Column": col,
                "Data Type": str(df[col].dtype),
                "Missing Count": null_cnt,
                "Missing %": null_pct,
                "Unique Values": unique_cnt,
                "IQR Outliers": outlier_cnt,
            }
        )

    date_range_str = "N/A"
    if "order_date" in df.columns:
        dt = pd.to_datetime(df["order_date"], errors="coerce").dropna()
        if not dt.empty:
            date_range_str = f"{dt.min().strftime('%Y-%m-%d')} → {dt.max().strftime('%Y-%m-%d')}"

    # Weighted quality score (0-100)
    dup_penalty = min(20.0, (duplicate_rows / max(total_rows, 1)) * 100.0)
    miss_penalty = min(40.0, (missing_cells / total_cells) * 150.0)
    quality_score = round(max(0.0, 100.0 - dup_penalty - miss_penalty), 1)

    return {
        "total_rows": total_rows,
        "total_cols": total_cols,
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "completeness_pct": completeness_pct,
        "quality_score": quality_score,
        "date_range": date_range_str,
        "column_profile": pd.DataFrame(col_summary),
        "numeric_summary": df.select_dtypes(include="number").describe().round(2) if not df.empty else pd.DataFrame(),
    }


def clean_dataset(
    df: pd.DataFrame,
    remove_duplicates: bool = True,
    missing_strategy: str = "smart",
    drop_invalid_dates: bool = True,
    cap_outliers: bool = False,
) -> tuple[pd.DataFrame, dict]:
    """Clean a DataFrame according to user-selected strategies and return an audit summary."""
    cleaned = df.copy()
    initial_rows = len(cleaned)
    dups_removed = 0
    invalid_dates_removed = 0
    missing_before = int(cleaned.isna().sum().sum())
    outliers_capped = 0

    if remove_duplicates:
        before = len(cleaned)
        synth_cols = set(df.attrs.get("synthetic_cols", []))
        dedup_subset = [c for c in cleaned.columns if c not in synth_cols]
        cleaned = cleaned.drop_duplicates(subset=dedup_subset if dedup_subset else None).reset_index(drop=True)
        dups_removed = before - len(cleaned)

    if drop_invalid_dates and "order_date" in cleaned.columns:
        cleaned["order_date"] = pd.to_datetime(cleaned["order_date"], errors="coerce")
        before = len(cleaned)
        cleaned = cleaned.dropna(subset=["order_date"]).reset_index(drop=True)
        invalid_dates_removed = before - len(cleaned)

    if missing_strategy == "drop":
        cleaned = cleaned.dropna().reset_index(drop=True)
    elif missing_strategy in ("smart", "median_mode"):
        for col in cleaned.columns:
            if cleaned[col].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[col]):
                    med = cleaned[col].median()
                    cleaned[col] = cleaned[col].fillna(0.0 if pd.isna(med) else med)
                elif pd.api.types.is_datetime64_any_dtype(cleaned[col]):
                    mode_vals = cleaned[col].mode(dropna=True)
                    if not mode_vals.empty:
                        cleaned[col] = cleaned[col].fillna(mode_vals.iloc[0])
                else:
                    mode_vals = cleaned[col].mode(dropna=True)
                    fill_val = mode_vals.iloc[0] if not mode_vals.empty else "Unknown"
                    cleaned[col] = cleaned[col].fillna(fill_val)
    elif missing_strategy == "zero_unknown":
        for col in cleaned.columns:
            if cleaned[col].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[col]):
                    cleaned[col] = cleaned[col].fillna(0.0)
                elif not pd.api.types.is_datetime64_any_dtype(cleaned[col]):
                    cleaned[col] = cleaned[col].fillna("Unknown")

    if cap_outliers:
        for col in ("sales", "profit", "quantity", "unit_price"):
            if col in cleaned.columns and pd.api.types.is_numeric_dtype(cleaned[col]) and len(cleaned) >= 10:
                q1 = cleaned[col].quantile(0.25)
                q3 = cleaned[col].quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    lower = q1 - 1.5 * iqr
                    upper = q3 + 1.5 * iqr
                    mask = (cleaned[col] < lower) | (cleaned[col] > upper)
                    outliers_capped += int(mask.sum())
                    cleaned[col] = cleaned[col].clip(lower=lower, upper=upper)

    missing_after = int(cleaned.isna().sum().sum())
    audit = {
        "initial_rows": initial_rows,
        "final_rows": len(cleaned),
        "rows_removed": initial_rows - len(cleaned),
        "duplicates_removed": dups_removed,
        "invalid_dates_removed": invalid_dates_removed,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "missing_resolved": max(0, missing_before - missing_after),
        "outliers_capped": outliers_capped,
    }
    return cleaned, audit
