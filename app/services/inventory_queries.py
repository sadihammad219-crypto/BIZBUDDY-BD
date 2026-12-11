from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

import pandas as pd

from app.services.database import DEFAULT_DATABASE_PATH
from app.services.inventory_analysis import build_inventory_risk_report


ROOT_DIR = Path(__file__).resolve().parents[2]

DAILY_DEMAND_PATH = (
    ROOT_DIR / "data/processed/daily_product_demand.csv"
)

FORECAST_PATH = (
    ROOT_DIR / "reports/forecasting/next_30_days_forecast.csv"
)


@contextmanager
def _database_connection() -> Iterator[sqlite3.Connection]:
    if not DEFAULT_DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"Database not found: {DEFAULT_DATABASE_PATH}"
        )

    connection = sqlite3.connect(
        DEFAULT_DATABASE_PATH,
        timeout=5,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
    finally:
        connection.close()


def _build_inventory_filters(
    product_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[str, list]:
    conditions = []
    parameters = []

    if product_id is not None:
        conditions.append("i.product_id = ?")
        parameters.append(product_id)

    if start_date is not None:
        conditions.append("i.snapshot_date >= ?")
        parameters.append(start_date.isoformat())

    if end_date is not None:
        conditions.append(
            "i.snapshot_date < date(?, '+1 day')"
        )
        parameters.append(end_date.isoformat())

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, parameters


def list_inventory(
    limit: int = 50,
    offset: int = 0,
    product_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[list[dict], int]:

    where_clause, parameters = _build_inventory_filters(
        product_id,
        start_date,
        end_date,
    )

    with _database_connection() as connection:
        total = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM inventory i
            {where_clause}
            """,
            parameters,
        ).fetchone()[0]

        rows = connection.execute(
            f"""
            SELECT
                i.product_id,
                p.product_name,
                p.category,
                p.unit,
                i.snapshot_date,
                i.stock_on_hand,
                i.reorder_level,
                i.lead_time_days
            FROM inventory i
            JOIN products p ON p.product_id = i.product_id
            {where_clause}
            ORDER BY i.snapshot_date DESC, i.product_id
            LIMIT ? OFFSET ?
            """,
            [*parameters, limit, offset],
        ).fetchall()

    return [dict(row) for row in rows], total


def get_inventory_summary() -> dict:
    with _database_connection() as connection:
        row = connection.execute(
            """
            WITH latest_dates AS (
                SELECT
                    product_id,
                    MAX(snapshot_date) AS latest_date
                FROM inventory
                GROUP BY product_id
            ),
            latest AS (
                SELECT i.*
                FROM inventory i
                JOIN latest_dates ld
                  ON i.product_id = ld.product_id
                 AND i.snapshot_date = ld.latest_date
            )
            SELECT
                COUNT(*) AS products_tracked,

                (SELECT COUNT(*) FROM inventory)
                    AS snapshot_records,

                MAX(snapshot_date) AS latest_snapshot_date,

                COALESCE(
                    SUM(
                        CASE
                            WHEN stock_on_hand <= reorder_level
                            THEN 1 ELSE 0
                        END
                    ), 0
                ) AS products_at_or_below_reorder_level,

                COALESCE(
                    SUM(
                        CASE
                            WHEN stock_on_hand = 0
                            THEN 1 ELSE 0
                        END
                    ), 0
                ) AS products_out_of_stock

            FROM latest
            """
        ).fetchone()

    return dict(row)


def get_inventory_risk_report() -> pd.DataFrame:
    missing_files = [
        path
        for path in [DAILY_DEMAND_PATH, FORECAST_PATH]
        if not path.is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Required inventory analysis files missing: {missing_files}"
        )

    with _database_connection() as connection:
        inventory = pd.read_sql_query(
            """
            SELECT
                product_id,
                snapshot_date,
                stock_on_hand,
                reorder_level,
                lead_time_days
            FROM inventory
            """,
            connection,
            parse_dates=["snapshot_date"],
        )

        products = pd.read_sql_query(
            """
            SELECT product_id, product_name, category, unit
            FROM products
            """,
            connection,
        )

    daily_demand = pd.read_csv(
        DAILY_DEMAND_PATH,
        parse_dates=["date"],
    )

    forecasts = pd.read_csv(
        FORECAST_PATH,
        parse_dates=["forecast_date"],
    )

    return build_inventory_risk_report(
        inventory=inventory,
        daily_demand=daily_demand,
        forecasts=forecasts,
        products=products,
        review_period_days=7,
        z_score=1.645,
    )
