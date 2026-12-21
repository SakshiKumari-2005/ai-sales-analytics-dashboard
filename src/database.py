"""Optional SQLite persistence layer for saving and reloading datasets."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
import sqlite3
import pandas as pd

from src.config import SQLITE_DB_PATH


METADATA_TABLE = "_dataset_registry"


def _safe_table_name(name: str) -> str:
    """Sanitize a user-provided dataset label into a safe SQLite table name."""
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower()).strip("_")
    if not cleaned:
        cleaned = "dataset"
    if cleaned[0].isdigit():
        cleaned = f"ds_{cleaned}"
    return f"sales_{cleaned[:48]}"


def _get_connection(db_path: Path = SQLITE_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {METADATA_TABLE} (
            dataset_name TEXT PRIMARY KEY,
            table_name TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            column_count INTEGER NOT NULL,
            saved_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def save_dataset(df: pd.DataFrame, dataset_name: str, db_path: Path = SQLITE_DB_PATH) -> str:
    """Persist a DataFrame to SQLite and register its metadata."""
    if df is None or df.empty:
        raise ValueError("Cannot save an empty dataset to SQLite.")
    table_name = _safe_table_name(dataset_name)
    export_df = df.copy()
    for col in export_df.columns:
        if pd.api.types.is_datetime64_any_dtype(export_df[col]):
            export_df[col] = export_df[col].dt.strftime("%Y-%m-%d")

    conn = _get_connection(db_path)
    try:
        export_df.to_sql(table_name, conn, if_exists="replace", index=False)
        conn.execute(
            f"""
            INSERT INTO {METADATA_TABLE} (dataset_name, table_name, row_count, column_count, saved_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(dataset_name) DO UPDATE SET
                table_name = excluded.table_name,
                row_count = excluded.row_count,
                column_count = excluded.column_count,
                saved_at = excluded.saved_at
            """,
            (
                dataset_name.strip(),
                table_name,
                int(len(df)),
                int(len(df.columns)),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return table_name


def list_datasets(db_path: Path = SQLITE_DB_PATH) -> pd.DataFrame:
    """List all saved datasets stored in SQLite."""
    conn = _get_connection(db_path)
    try:
        meta = pd.read_sql_query(
            f"SELECT dataset_name, table_name, row_count, column_count, saved_at "
            f"FROM {METADATA_TABLE} ORDER BY saved_at DESC",
            conn,
        )
    finally:
        conn.close()
    return meta


def load_dataset(dataset_name: str, db_path: Path = SQLITE_DB_PATH) -> pd.DataFrame:
    """Load a saved dataset by name from SQLite."""
    conn = _get_connection(db_path)
    try:
        cur = conn.execute(
            f"SELECT table_name FROM {METADATA_TABLE} WHERE dataset_name = ?",
            (dataset_name,),
        )
        row = cur.fetchone()
        if not row:
            raise KeyError(f"Dataset '{dataset_name}' not found in SQLite database.")
        table_name = row[0]
        # Verify table_name conforms to strict alphanumeric pattern before SQL interpolation
        if not re.fullmatch(r"[a-zA-Z0-9_]+", table_name):
            raise ValueError("Invalid table identifier in metadata registry.")
        df = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)
        if "order_date" in df.columns:
            df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
        return df
    finally:
        conn.close()


def delete_dataset(dataset_name: str, db_path: Path = SQLITE_DB_PATH) -> bool:
    """Delete a saved dataset and its metadata from SQLite."""
    conn = _get_connection(db_path)
    try:
        cur = conn.execute(
            f"SELECT table_name FROM {METADATA_TABLE} WHERE dataset_name = ?",
            (dataset_name,),
        )
        row = cur.fetchone()
        if not row:
            return False
        table_name = row[0]
        if re.fullmatch(r"[a-zA-Z0-9_]+", table_name):
            conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        conn.execute(
            f"DELETE FROM {METADATA_TABLE} WHERE dataset_name = ?",
            (dataset_name,),
        )
        conn.commit()
        return True
    finally:
        conn.close()
