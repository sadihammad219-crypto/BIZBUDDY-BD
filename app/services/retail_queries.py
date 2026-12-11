from __future__ import annotations

import sqlite3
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
