from __future__ import annotations

import sqlite3
from datetime import date
from contextlib import contextmanager
from typing import Iterator

from app.services.database import DEFAULT_DATABASE_PATH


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


def list_products(
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    with _database_connection() as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        rows = connection.execute(
            """
            SELECT product_id, product_name, category, unit
            FROM products
            ORDER BY product_id
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

    return [dict(row) for row in rows], total


def get_product(product_id: str) -> dict | None:
    with _database_connection() as connection:
        row = connection.execute(
            """
            SELECT product_id, product_name, category, unit
            FROM products
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchone()

    return dict(row) if row else None


def create_product(data: dict) -> dict:
    with _database_connection() as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO products (
                    product_id,
                    product_name,
                    category,
                    unit
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    data["product_id"],
                    data["product_name"],
                    data["category"],
                    data["unit"],
                ),
            )

    return get_product(data["product_id"])


def update_product(
    product_id: str,
    data: dict,
) -> dict | None:
    with _database_connection() as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE products
                SET product_name = ?,
                    category = ?,
                    unit = ?
                WHERE product_id = ?
                """,
                (
                    data["product_name"],
                    data["category"],
                    data["unit"],
                    product_id,
                ),
            )

            if cursor.rowcount == 0:
                return None

    return get_product(product_id)


def delete_product(product_id: str) -> bool:
    with _database_connection() as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM products WHERE product_id = ?",
                (product_id,),
            )

    return cursor.rowcount > 0


# SALES_QUERY_FUNCTIONS


def _build_sales_filters(
    product_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[str, list]:
    conditions = []
    parameters = []

    if product_id is not None:
        conditions.append("s.product_id = ?")
        parameters.append(product_id)

    if start_date is not None:
        conditions.append("s.transaction_date >= ?")
        parameters.append(start_date.isoformat())

    if end_date is not None:
        conditions.append(
            "s.transaction_date < date(?, '+1 day')"
        )
        parameters.append(end_date.isoformat())

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, parameters


def list_sales(
    limit: int = 50,
    offset: int = 0,
    product_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[list[dict], int]:
    where_clause, parameters = _build_sales_filters(
        product_id,
        start_date,
        end_date,
    )

    with _database_connection() as connection:
        total = connection.execute(
            f"SELECT COUNT(*) FROM sales s{where_clause}",
            parameters,
        ).fetchone()[0]

        rows = connection.execute(
            f"""
            SELECT
                s.sale_id,
                s.transaction_id,
                s.transaction_date,
                s.product_id,
                p.product_name,
                s.quantity,
                s.unit_price,
                s.unit_cost,
                s.discount_amount,
                s.quantity * s.unit_price AS gross_revenue,
                s.quantity * s.unit_price - s.discount_amount
                    AS net_revenue,
                s.quantity * s.unit_price
                    - s.discount_amount
                    - s.quantity * s.unit_cost AS gross_profit
            FROM sales s
            JOIN products p ON p.product_id = s.product_id
            {where_clause}
            ORDER BY s.transaction_date DESC, s.sale_id DESC
            LIMIT ? OFFSET ?
            """,
            [*parameters, limit, offset],
        ).fetchall()

    return [dict(row) for row in rows], total


def get_sale(sale_id: str) -> dict | None:
    with _database_connection() as connection:
        row = connection.execute(
            """
            SELECT
                s.sale_id,
                s.transaction_id,
                s.transaction_date,
                s.product_id,
                p.product_name,
                s.quantity,
                s.unit_price,
                s.unit_cost,
                s.discount_amount,
                s.quantity * s.unit_price AS gross_revenue,
                s.quantity * s.unit_price - s.discount_amount
                    AS net_revenue,
                s.quantity * s.unit_price
                    - s.discount_amount
                    - s.quantity * s.unit_cost AS gross_profit
            FROM sales s
            JOIN products p ON p.product_id = s.product_id
            WHERE s.sale_id = ?
            """,
            (sale_id,),
        ).fetchone()

    return dict(row) if row else None


def get_sales_summary(
    product_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    where_clause, parameters = _build_sales_filters(
        product_id,
        start_date,
        end_date,
    )

    with _database_connection() as connection:
        row = connection.execute(
            f"""
            SELECT
                COUNT(*) AS sales_records,
                COUNT(DISTINCT s.transaction_id) AS transactions,
                COALESCE(SUM(s.quantity), 0) AS units_sold,
                COALESCE(
                    SUM(s.quantity * s.unit_price), 0
                ) AS gross_revenue,
                COALESCE(
                    SUM(s.discount_amount), 0
                ) AS total_discount,
                COALESCE(
                    SUM(s.quantity * s.unit_price - s.discount_amount), 0
                ) AS net_revenue,
                COALESCE(
                    SUM(s.quantity * s.unit_cost), 0
                ) AS cost_of_goods_sold,
                COALESCE(
                    SUM(
                        s.quantity * s.unit_price
                        - s.discount_amount
                        - s.quantity * s.unit_cost
                    ), 0
                ) AS gross_profit
            FROM sales s
            {where_clause}
            """,
            parameters,
        ).fetchone()

    result = dict(row)

    result["average_transaction_value"] = (
        result["net_revenue"] / result["transactions"]
        if result["transactions"]
        else 0.0
    )

    return result
