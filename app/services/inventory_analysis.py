
from __future__ import annotations

import numpy as np
import pandas as pd


def _forecast_demand_for_days(
    forecast: pd.DataFrame,
    days: int,
    average_daily_demand: float,
) -> float:
    """Estimate demand over a specified future period."""

    if days <= 0:
        return 0.0

    quantities = (
        forecast.sort_values("days_ahead")["predicted_quantity"]
        .tolist()
    )

    available_days = min(days, len(quantities))

    demand = sum(quantities[:available_days])

    # Extrapolate when the requested period exceeds forecast horizon.
    remaining_days = days - available_days

    demand += remaining_days * average_daily_demand

    return float(demand)


def build_inventory_risk_report(
    inventory: pd.DataFrame,
    daily_demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    products: pd.DataFrame,
    review_period_days: int = 7,
    z_score: float = 1.645,
) -> pd.DataFrame:
    """
    Combine historical demand, future forecasts and inventory
    to generate stock risk and replenishment recommendations.
    """

    if review_period_days < 0:
        raise ValueError("Review period cannot be negative.")

    if z_score < 0:
        raise ValueError("Z-score cannot be negative.")

    required_inventory = {
        "product_id",
        "snapshot_date",
        "stock_on_hand",
        "lead_time_days",
    }

    required_demand = {
        "product_id",
        "date",
        "quantity_sold",
    }

    required_forecast = {
        "product_id",
        "forecast_date",
        "days_ahead",
        "predicted_quantity",
    }

    for name, frame, required in [
        ("inventory", inventory, required_inventory),
        ("daily_demand", daily_demand, required_demand),
        ("forecasts", forecasts, required_forecast),
    ]:
        missing = required - set(frame.columns)

        if missing:
            raise ValueError(
                f"{name} missing columns: {sorted(missing)}"
            )

    inventory = inventory.copy()
    daily_demand = daily_demand.copy()
    forecasts = forecasts.copy()

    # Normalize date columns.
    inventory["snapshot_date"] = pd.to_datetime(
        inventory["snapshot_date"]
    )

    daily_demand["date"] = pd.to_datetime(
        daily_demand["date"]
    )

    forecasts["forecast_date"] = pd.to_datetime(
        forecasts["forecast_date"]
    )

    latest_inventory_date = inventory["snapshot_date"].max()

    if forecasts["forecast_date"].min() <= latest_inventory_date:
        raise ValueError(
            "Forecast must start after the latest inventory snapshot."
        )

    if forecasts.duplicated(
        subset=["product_id", "forecast_date"]
    ).any():
        raise ValueError("Duplicate product-date forecast records found.")

    if (forecasts["predicted_quantity"] < 0).any():
        raise ValueError("Forecast quantities cannot be negative.")

    # Get the latest inventory snapshot for each product.
    latest_inventory = (
        inventory.sort_values("snapshot_date")
        .groupby("product_id", as_index=False)
        .tail(1)
        .copy()
    )

    # Calculate historical demand variability using
    # the last 28 observations for each product.
    recent_history = (
        daily_demand.sort_values("date")
        .groupby("product_id", group_keys=False)
        .tail(28)
    )

    demand_stats = (
        recent_history.groupby("product_id")["quantity_sold"]
        .agg(
            historical_daily_mean="mean",
            historical_daily_std="std",
        )
        .fillna(0)
    )

    forecasts_by_product = {
        product_id: group.sort_values("days_ahead")
        for product_id, group in forecasts.groupby("product_id")
    }

    product_info = products.set_index("product_id")

    results = []

    for _, stock_row in latest_inventory.iterrows():

        product_id = stock_row["product_id"]

        if product_id not in forecasts_by_product:
            raise ValueError(
                f"Missing forecast for product {product_id}"
            )

        if product_id not in product_info.index:
            raise ValueError(
                f"Unknown product ID: {product_id}"
            )

        product_forecast = forecasts_by_product[product_id]

        if product_id not in demand_stats.index:
            raise ValueError(
                f"Missing historical demand for product {product_id}"
            )

        product = product_info.loc[product_id]

        current_stock = float(stock_row["stock_on_hand"])

        lead_time = int(stock_row["lead_time_days"])

        if lead_time < 0 or lead_time != stock_row["lead_time_days"]:
            raise ValueError(
                f"Invalid lead time for {product_id}"
            )

        historical_mean = float(
            demand_stats.loc[product_id, "historical_daily_mean"]
        )

        historical_std = float(
            demand_stats.loc[product_id, "historical_daily_std"]
        )

        predicted_daily_mean = float(
            product_forecast["predicted_quantity"].mean()
        )

        # Demand expected during supplier lead time.
        lead_time_demand = _forecast_demand_for_days(
            product_forecast,
            lead_time,
            predicted_daily_mean,
        )

        # Safety stock based on historical daily variability.
        safety_stock = (
            z_score
            * historical_std
            * np.sqrt(lead_time)
        )

        reorder_point = lead_time_demand + safety_stock

        # Target stock includes supplier lead time
        # and an additional review period.
        target_period = lead_time + review_period_days

        target_stock = (
            _forecast_demand_for_days(
                product_forecast,
                target_period,
                predicted_daily_mean,
            )
            + safety_stock
        )

        suggested_reorder = max(
            0.0,
            target_stock - current_stock,
        )

        # Estimate stockout date using cumulative future demand.
        sorted_forecast = product_forecast.sort_values(
            "forecast_date"
        )

        cumulative_demand = (
            sorted_forecast["predicted_quantity"].cumsum()
        )

        stockout_mask = cumulative_demand >= current_stock

        stockout_date = None
        days_until_stockout = None

        if stockout_mask.any():
            first_stockout_index = stockout_mask[
                stockout_mask
            ].index[0]

            stockout_row = sorted_forecast.loc[
                first_stockout_index
            ]

            stockout_date = stockout_row["forecast_date"].date().isoformat()

            days_until_stockout = int(
                stockout_row["days_ahead"]
            )

        # Estimated stock coverage.
        if predicted_daily_mean > 0:
            stock_coverage_days = (
                current_stock / predicted_daily_mean
            )
        else:
            stock_coverage_days = float("inf")

        # Inventory risk classification.
        if (
            days_until_stockout is not None
            and days_until_stockout <= lead_time
        ):
            risk_level = "CRITICAL"

        elif current_stock <= reorder_point:
            risk_level = "HIGH"

        elif current_stock <= target_stock:
            risk_level = "MEDIUM"

        else:
            risk_level = "LOW"

        results.append({
            "product_id": product_id,
            "product_name": product["product_name"],
            "category": product["category"],
            "unit": product["unit"],

            "snapshot_date": stock_row["snapshot_date"].date().isoformat(),

            "current_stock": round(current_stock, 2),

            "historical_daily_mean": round(
                historical_mean, 3
            ),

            "historical_daily_std": round(
                historical_std, 3
            ),

            "predicted_daily_demand": round(
                predicted_daily_mean, 3
            ),

            "lead_time_days": lead_time,

            "lead_time_demand": round(
                lead_time_demand, 2
            ),

            "safety_stock": round(
                safety_stock, 2
            ),

            "reorder_point": round(
                reorder_point, 2
            ),

            "target_stock": round(
                target_stock, 2
            ),

            "stock_coverage_days": (
                round(stock_coverage_days, 2)
                if np.isfinite(stock_coverage_days)
                else None
            ),

            "estimated_stockout_date": stockout_date,

            "days_until_stockout": days_until_stockout,

            "suggested_reorder_quantity": round(
                suggested_reorder, 2
            ),

            "risk_level": risk_level,
        })

    report = pd.DataFrame(results)

    risk_order = {
        "CRITICAL": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3,
    }

    report["_risk_order"] = report["risk_level"].map(risk_order)

    report = (
        report.sort_values(
            ["_risk_order", "days_until_stockout"],
            na_position="last",
        )
        .drop(columns="_risk_order")
        .reset_index(drop=True)
    )

    return report
