from datetime import date

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.sales import (
    SaleResponse,
    SalesListResponse,
    SalesSummaryResponse,
)
from app.services import retail_queries


router = APIRouter(
    prefix="/api/v1/sales",
    tags=["Sales"],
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


# Keep the static summary route before the dynamic sale_id route.
@router.get("/summary", response_model=SalesSummaryResponse)
def sales_summary(
    product_id: str | None = Query(default=None, min_length=1),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    return retail_queries.get_sales_summary(
        product_id=product_id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("", response_model=SalesListResponse)
def list_sales(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    product_id: str | None = Query(default=None, min_length=1),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    items, total = retail_queries.list_sales(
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


@router.get("/{sale_id}", response_model=SaleResponse)
def get_sale(sale_id: str):
    sale = retail_queries.get_sale(sale_id)

    if sale is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sale record not found.",
        )

    return sale
