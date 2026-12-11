from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from app.services.feedback_queries import get_feedback_summary


ROOT_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

BUSINESS_METRICS_PATH = PROCESSED_DIR / "business_metrics.csv"
DAILY_SALES_PATH = PROCESSED_DIR / "daily_sales.csv"
MONTHLY_SALES_PATH = PROCESSED_DIR / "monthly_sales.csv"
PRODUCT_PERFORMANCE_PATH = PROCESSED_DIR / "product_performance.csv"
CATEGORY_PERFORMANCE_PATH = PROCESSED_DIR / "category_performance.csv"


def _load_csv(
    path: Path,
    required_columns: set[str],
) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Analytics data not found: {path}")

    frame = pd.read_csv(path)

    missing = required_columns - set(frame.columns)

    if missing:
        raise ValueError(
            f"{path.name} is missing columns: {sorted(missing)}"
        )

    return frame


def _paginate(
    frame: pd.DataFrame,
    limit: int,
    offset: int,
) -> tuple[list[dict], int]:
    total = len(frame)
    selected = frame.iloc[offset:offset + limit]

    records = (
        selected.astype(object)
        .where(pd.notna(selected), None)
        .to_dict(orient="records")
    )

    return records, total


def get_business_overview() -> dict:
    frame = _load_csv(
        BUSINESS_METRICS_PATH,
        {"metric", "value"},
    )

    metrics = {}

    for _, row in frame.iterrows():
        metrics[row["metric"]] = float(row["value"])

    required = {
        "total_transactions",
        "total_sales_lines",
        "total_units_sold",
        "gross_revenue",
        "total_discounts",
        "net_revenue",
        "cost_of_goods_sold",
        "gross_profit",
    }

    missing = required - set(metrics)

    if missing:
        raise ValueError(
            f"Business metrics missing: {sorted(missing)}"
        )

    transactions = int(metrics["total_transactions"])
    net_revenue = metrics["net_revenue"]

    return {
        "total_transactions": transactions,
        "total_sales_lines": int(metrics["total_sales_lines"]),
        "total_units_sold": metrics["total_units_sold"],
        "gross_revenue": metrics["gross_revenue"],
        "total_discounts": metrics["total_discounts"],
        "net_revenue": net_revenue,
        "cost_of_goods_sold": metrics["cost_of_goods_sold"],
        "gross_profit": metrics["gross_profit"],
        "gross_margin_pct": (
            metrics["gross_profit"] / net_revenue * 100
            if net_revenue else 0.0
        ),
        "average_transaction_value": (
            net_revenue / transactions if transactions else 0.0
        ),
    }


def get_sales_trends(
    granularity: str = "daily",
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[dict], int]:
    if granularity == "daily":
        path = DAILY_SALES_PATH
        date_column = "sale_date"

    elif granularity == "monthly":
        path = MONTHLY_SALES_PATH
        date_column = "month"

    else:
        raise ValueError("Granularity must be daily or monthly.")

    required = {
        date_column,
        "revenue",
        "gross_profit",
        "units_sold",
        "transactions",
    }

    frame = _load_csv(path, required)

    periods = pd.to_datetime(
        frame[date_column],
        errors="coerce",
    )

    if periods.isna().any():
        raise ValueError(
            f"Invalid dates found in {path.name}."
        )

    if granularity == "daily":
        if start_date:
            frame = frame.loc[periods.dt.date >= start_date]

        if end_date:
            frame = frame.loc[periods.dt.date <= end_date]

    else:
        # Include a month when any part of it overlaps
        # the requested inclusive date interval.
        if start_date:
            month_end = periods + pd.offsets.MonthEnd(0)
            frame = frame.loc[
                month_end.dt.date >= start_date
            ]

        if end_date:
            frame = frame.loc[
                periods.dt.date <= end_date
            ]

    frame = frame.sort_values(
        date_column,
        ascending=True,
    ).copy()

    frame["period"] = (
        pd.to_datetime(frame[date_column])
        .dt.strftime("%Y-%m-%d")
        if granularity == "daily"
        else pd.to_datetime(frame[date_column]).dt.strftime("%Y-%m")
    )

    frame = frame[
        [
            "period",
            "revenue",
            "gross_profit",
            "units_sold",
            "transactions",
        ]
    ]

    return _paginate(frame, limit, offset)


def get_product_performance(
    category: str | None = None,
    order_by: str = "revenue",
    sort_order: str = "desc",
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    allowed_columns = {
        "revenue",
        "gross_profit",
        "total_quantity",
        "transactions",
    }

    if order_by not in allowed_columns:
        raise ValueError("Unsupported product sort field.")

    frame = _load_csv(
        PRODUCT_PERFORMANCE_PATH,
        {
            "product_id",
            "total_quantity",
            "revenue",
            "gross_profit",
            "transactions",
            "product_name",
            "category",
            "unit",
            "gross_margin_pct",
        },
    )

    if category is not None:
        frame = frame.loc[
            frame["category"] == category
        ]

    frame = frame.sort_values(
        order_by,
        ascending=sort_order == "asc",
    )

    return _paginate(frame, limit, offset)


def get_category_performance(
    order_by: str = "revenue",
    sort_order: str = "desc",
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    allowed_columns = {
        "revenue",
        "gross_profit",
        "quantity_sold",
        "products",
    }

    if order_by not in allowed_columns:
        raise ValueError("Unsupported category sort field.")

    frame = _load_csv(
        CATEGORY_PERFORMANCE_PATH,
        {
            "category",
            "products",
            "quantity_sold",
            "revenue",
            "gross_profit",
        },
    )

    frame = frame.sort_values(
        order_by,
        ascending=sort_order == "asc",
    )

    return _paginate(frame, limit, offset)


def get_analytics_feedback(
    product_id: str | None = None,
    language: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    return get_feedback_summary(
        product_id=product_id,
        language=language,
        start_date=start_date,
        end_date=end_date,
    )
