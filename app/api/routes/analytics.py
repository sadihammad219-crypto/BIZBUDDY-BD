from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    CategoryPerformanceResponse,
    ProductPerformanceResponse,
    SalesTrendsResponse,
)
from app.schemas.feedback import FeedbackSummaryResponse
from app.services import analytics_queries


router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Business Analytics"],
)


def validate_date_range(
    start_date: date | None,
    end_date: date | None,
) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date cannot be later than end_date.",
        )


def _service_error(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=503,
        detail=f"Analytics data unavailable: {exc}",
    )


@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
)
def business_overview():
    try:
        return analytics_queries.get_business_overview()
    except (FileNotFoundError, ValueError) as exc:
        raise _service_error(exc) from exc


@router.get(
    "/sales-trends",
    response_model=SalesTrendsResponse,
)
def sales_trends(
    granularity: Literal["daily", "monthly"] = "daily",
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    validate_date_range(start_date, end_date)

    try:
        items, total = analytics_queries.get_sales_trends(
            granularity=granularity,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise _service_error(exc) from exc

    return {
        "granularity": granularity,
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/products",
    response_model=ProductPerformanceResponse,
)
def product_performance(
    category: str | None = Query(default=None, min_length=1),
    order_by: Literal[
        "revenue", "gross_profit", "total_quantity", "transactions"
    ] = "revenue",
    sort_order: Literal["asc", "desc"] = "desc",
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        items, total = analytics_queries.get_product_performance(
            category=category,
            order_by=order_by,
            sort_order=sort_order,
            limit=limit,
            offset=offset,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise _service_error(exc) from exc

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/categories",
    response_model=CategoryPerformanceResponse,
)
def category_performance(
    order_by: Literal[
        "revenue", "gross_profit", "quantity_sold", "products"
    ] = "revenue",
    sort_order: Literal["asc", "desc"] = "desc",
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        items, total = analytics_queries.get_category_performance(
            order_by=order_by,
            sort_order=sort_order,
            limit=limit,
            offset=offset,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise _service_error(exc) from exc

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/feedback",
    response_model=FeedbackSummaryResponse,
)
def feedback_analytics(
    product_id: str | None = Query(default=None, min_length=1),
    language: str | None = Query(default=None, min_length=1),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    try:
        return analytics_queries.get_analytics_feedback(
            product_id=product_id,
            language=language,
            start_date=start_date,
            end_date=end_date,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise _service_error(exc) from exc
