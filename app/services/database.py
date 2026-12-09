from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Iterator, Sequence

import pandas as pd

from app.services.data_ingestion import RetailDataset


ROOT_DIR = Path(__file__).resolve().parents[2]

DEFAULT_DATABASE_PATH = (
    ROOT_DIR / "data" / "database" / "bizbuddy.db"
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    transaction_date TEXT NOT NULL,
    product_id TEXT NOT NULL,
    quantity REAL NOT NULL CHECK (quantity > 0),
    unit_price REAL NOT NULL CHECK (unit_price >= 0),
    unit_cost REAL NOT NULL CHECK (unit_cost >= 0),
    discount_amount REAL NOT NULL CHECK (discount_amount >= 0),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id TEXT NOT NULL,
    snapshot_date TEXT NOT NULL,
    stock_on_hand REAL NOT NULL CHECK (stock_on_hand >= 0),
    reorder_level REAL NOT NULL CHECK (reorder_level >= 0),
    lead_time_days INTEGER NOT NULL CHECK (lead_time_days >= 0),
    PRIMARY KEY (product_id, snapshot_date),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id TEXT PRIMARY KEY,
    feedback_date TEXT NOT NULL,
    product_id TEXT NOT NULL,
    review_text TEXT NOT NULL,
    language TEXT NOT NULL,
    sentiment_label TEXT,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE INDEX IF NOT EXISTS idx_sales_product_date
ON sales(product_id, transaction_date);

CREATE INDEX IF NOT EXISTS idx_inventory_snapshot_date
ON inventory(snapshot_date);

CREATE INDEX IF NOT EXISTS idx_feedback_product_date
ON feedback(product_id, feedback_date);

CREATE INDEX IF NOT EXISTS idx_feedback_language_sentiment
ON feedback(language, sentiment_label);
"""


TABLE_COLUMNS = {
    "products": [
        "product_id", "product_name", "category", "unit"
    ],
    "sales": [
        "sale_id", "transaction_id", "transaction_date",
        "product_id", "quantity", "unit_price",
        "unit_cost", "discount_amount"
    ],
    "inventory": [
        "product_id", "snapshot_date", "stock_on_hand",
        "reorder_level", "lead_time_days"
    ],
    "feedback": [
        "feedback_id", "feedback_date", "product_id",
        "review_text", "language", "sentiment_label"
    ],
}


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def initialize_database(
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> Path:
    """Create the SQLite database and its tables and indexes."""

    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = _connect(database_path)

    try:
        connection.executescript(SCHEMA_SQL)
        connection.commit()
    finally:
        connection.close()

    return database_path


def _to_sqlite_value(value: object) -> object:
    """Convert pandas and NumPy scalar values to SQLite-compatible values."""

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if isinstance(value, pd.Timestamp):
        return value.isoformat(sep=" ")

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if hasattr(value, "item"):
        value = value.item()

    return value


def _iter_records(
    frame: pd.DataFrame,
    columns: Sequence[str],
) -> Iterator[tuple]:
    missing = set(columns) - set(frame.columns)

    if missing:
        raise ValueError(
            f"Missing database columns: {sorted(missing)}"
        )

    for row in frame.loc[:, columns].itertuples(
        index=False,
        name=None,
    ):
        yield tuple(_to_sqlite_value(value) for value in row)


def replace_retail_dataset(
    dataset: RetailDataset,
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> dict[str, int]:
    """
    Atomically replace all four retail tables with validated datasets.

    If an insertion fails, the previous database contents are preserved.
    """

    database_path = initialize_database(database_path)

    connection = _connect(database_path)

    try:
        with connection:
            # Delete child records before parent records.
            for table in ("feedback", "inventory", "sales", "products"):
                connection.execute(f"DELETE FROM {table}")

            # Insert products first to satisfy foreign keys.
            for table in ("products", "sales", "inventory", "feedback"):
                columns = TABLE_COLUMNS[table]

                placeholders = ", ".join("?" for _ in columns)
                column_names = ", ".join(columns)

                sql = (
                    f"INSERT INTO {table} ({column_names}) "
                    f"VALUES ({placeholders})"
                )

                connection.executemany(
                    sql,
                    _iter_records(
                        getattr(dataset, table),
                        columns,
                    ),
                )

    finally:
        connection.close()

    return get_database_summary(database_path)


def get_database_summary(
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> dict[str, int]:
    """Return the number of records stored in each database table."""

    database_path = Path(database_path)

    if not database_path.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database_path}"
        )

    connection = _connect(database_path)

    try:
        return {
            table: connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            for table in TABLE_COLUMNS
        }
    finally:
        connection.close()
