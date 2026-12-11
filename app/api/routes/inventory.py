from datetime import date
from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.inventory import (
    InventoryListResponse,
    InventoryRecordResponse,
    InventoryRiskListResponse,
    InventoryRiskResponse,
    InventorySummaryResponse,
)
from app.services import inventory_queries, retail_queries


router = APIRouter(
    prefix="/api/v1/inventory",
    tags=["Inventory"],
)


def validate_date_range(
    start_date: date | None,
    end_date: date | None,
) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date cannot be later than end_date.",
        )


# Static routes must be defined before /{product_id}.
@router.get(
    "/summary",
    response_model=InventorySummaryResponse,
)
def inventory_summary():
    return inventory_queries.get_inventory_summary()


@router.get(
    "/risks",
    response_model=InventoryRiskListResponse,
)
def inventory_risks(
    risk_level: Literal[
        "CRITICAL", "HIGH", "MEDIUM", "LOW"
    ] | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        report = inventory_queries.get_inventory_risk_report()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Inventory risk analysis unavailable: {exc}",
        ) from exc

    if risk_level is not None:
        report = report[
            report["risk_level"] == risk_level
        ]

    total = len(report)

    selected = (
        report.iloc[offset:offset + limit]
        .astype(object)
        .where(pd.notna(report.iloc[offset:offset + limit]), None)
    )

    return {
        "items": selected.to_dict(orient="records"),
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "",
    response_model=InventoryListResponse,
)
def list_inventory(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    product_id: str | None = Query(default=None, min_length=1),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    items, total = inventory_queries.list_inventory(
        limit=limit,
        offset=offset,
        product_id=product_id,
        start_date=start_date,
        end_date=end_date,
    )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/{product_id}",
    response_model=InventoryListResponse,
)
def inventory_history(
    product_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    items, total = inventory_queries.list_inventory(
        limit=limit,
        offset=offset,
        product_id=product_id,
        start_date=start_date,
        end_date=end_date,
    )

    if total == 0 and retail_queries.get_product(product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }
