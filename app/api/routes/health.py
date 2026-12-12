import sqlite3

from fastapi import APIRouter, HTTPException

from app.schemas.health import HealthResponse
from app.services.database import DEFAULT_DATABASE_PATH


router = APIRouter(tags=["Health"])

REQUIRED_TABLES = {
    "products",
    "sales",
    "inventory",
    "feedback",
}


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    if not DEFAULT_DATABASE_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail="SQLite database not found.",
        )

    connection = None
    try:
        connection = sqlite3.connect(DEFAULT_DATABASE_PATH, timeout=3)

        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        missing_tables = REQUIRED_TABLES - tables

        if missing_tables:
            raise HTTPException(
                status_code=503,
                detail=f"Missing database tables: {sorted(missing_tables)}",
            )

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="SQLite database is unavailable.",
        ) from exc

    finally:
        if connection is not None:
            connection.close()

    return HealthResponse(
        status="ok",
        database="connected",
    )
