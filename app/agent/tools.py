from __future__ import annotations

from datetime import date
from typing import Literal

from langchain_core.tools import tool

from app.services import (
    analytics_queries,
    feedback_queries,
    inventory_queries,
    retail_queries,
)


def _parse_date(value: str | None) -> date | None:
    if value is None:
        return None

    return date.fromisoformat(value)


def _validate_dates(
    start_date: str | None,
    end_date: str | None,
) -> tuple[date | None, date | None]:
    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if start and end and start > end:
        raise ValueError(
            "start_date cannot be later than end_date."
        )

    return start, end


def _validate_limit(limit: int, maximum: int = 100) -> None:
    if not 1 <= limit <= maximum:
        raise ValueError(
            f"Limit must be between 1 and {maximum}."
        )


@tool
def business_overview() -> dict:
    """Get overall business KPIs including revenue, profit, units and transactions."""
    return analytics_queries.get_business_overview()


@tool
def sales_summary(
    product_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """Get sales revenue, discounts, gross profit and transaction metrics. Dates use YYYY-MM-DD."""
    start, end = _validate_dates(start_date, end_date)

    return retail_queries.get_sales_summary(
        product_id=product_id,
        start_date=start,
        end_date=end,
    )


@tool
def sales_trends(
    granularity: Literal["daily", "monthly"] = "daily",
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 30,
) -> dict:
    """Get daily or monthly sales trends with revenue, profit, units and transactions. Dates use YYYY-MM-DD."""
    _validate_limit(limit)
    start, end = _validate_dates(start_date, end_date)

    items, total = analytics_queries.get_sales_trends(
        granularity=granularity,
        start_date=start,
        end_date=end,
        limit=limit,
        offset=0,
    )

    return {
        "granularity": granularity,
        "items": items,
        "total": total,
    }


@tool
def product_performance(
    category: str | None = None,
    order_by: Literal[
        "revenue",
        "gross_profit",
        "total_quantity",
        "transactions",
    ] = "revenue",
    limit: int = 10,
) -> dict:
    """Get product performance rankings by revenue, gross profit, quantity or transactions."""
    _validate_limit(limit)

    items, total = analytics_queries.get_product_performance(
        category=category,
        order_by=order_by,
        sort_order="desc",
        limit=limit,
        offset=0,
    )

    return {"items": items, "total": total}


@tool
def category_performance(
    order_by: Literal[
        "revenue",
        "gross_profit",
        "quantity_sold",
        "products",
    ] = "revenue",
    limit: int = 10,
) -> dict:
    """Get business performance grouped by product category."""
    _validate_limit(limit)

    items, total = analytics_queries.get_category_performance(
        order_by=order_by,
        sort_order="desc",
        limit=limit,
        offset=0,
    )

    return {"items": items, "total": total}


@tool
def list_products(limit: int = 20) -> dict:
    """List available products with their IDs, names, categories and units."""
    _validate_limit(limit)

    items, total = retail_queries.list_products(
        limit=limit,
        offset=0,
    )

    return {"items": items, "total": total}


@tool
def list_sales(
    product_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 20,
) -> dict:
    """Retrieve sales records with optional product and date filters. Dates use YYYY-MM-DD."""
    _validate_limit(limit)
    start, end = _validate_dates(start_date, end_date)

    items, total = retail_queries.list_sales(
        limit=limit,
        offset=0,
        product_id=product_id,
        start_date=start,
        end_date=end,
    )

    return {"items": items, "total": total}


@tool
def inventory_summary() -> dict:
    """Get current inventory coverage, tracked products and low-stock summary."""
    return inventory_queries.get_inventory_summary()


@tool
def inventory_risks(
    risk_level: Literal[
        "CRITICAL", "HIGH", "MEDIUM", "LOW"
    ] | None = None,
    limit: int = 20,
) -> dict:
    """Get inventory risk classifications, stockout estimates and suggested reorder quantities."""
    _validate_limit(limit)

    report = inventory_queries.get_inventory_risk_report()

    if risk_level is not None:
        report = report[
            report["risk_level"] == risk_level
        ]

    total = len(report)
    selected = report.iloc[:limit]

    items = (
        selected.astype(object)
        .where(selected.notna(), None)
        .to_dict(orient="records")
    )

    return {"items": items, "total": total}


@tool
def feedback_summary(
    product_id: str | None = None,
    language: str | None = None,
) -> dict:
    """Summarize customer feedback, languages, reference sentiment and AI-predicted sentiment separately."""
    return feedback_queries.get_feedback_summary(
        product_id=product_id,
        language=language,
    )


@tool
def search_customer_feedback(
    product_id: str | None = None,
    language: str | None = None,
    sentiment: Literal[
        "positive", "negative", "neutral"
    ] | None = None,
    limit: int = 10,
) -> dict:
    """Search customer reviews by product, language and AI-predicted sentiment."""
    _validate_limit(limit)

    items, total = feedback_queries.list_feedback(
        limit=limit,
        offset=0,
        product_id=product_id,
        language=language,
        sentiment=sentiment,
    )

    return {"items": items, "total": total}


ANALYTICAL_TOOLS = [
    business_overview,
    sales_summary,
    sales_trends,
    product_performance,
    category_performance,
    list_products,
    list_sales,
    inventory_summary,
    inventory_risks,
    feedback_summary,
    search_customer_feedback,
]
