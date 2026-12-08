
from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT_DIR / "data/processed/daily_product_demand.csv"

MODEL_PATH = ROOT_DIR / "models/sales_forecasting_random_forest.joblib"

OUTPUT_DIR = ROOT_DIR / "reports/forecasting"


def build_features(
    product_id: str,
    category: str,
    unit: str,
    history: list[float],
    forecast_date: pd.Timestamp,
) -> dict:

    if len(history) < 28:
        raise ValueError(
            f"Insufficient history for product {product_id}"
        )

    weekday = forecast_date.dayofweek
    day_of_year = forecast_date.dayofyear

    recent_7 = history[-7:]
    recent_28 = history[-28:]

    return {
        "product_id": product_id,
        "category": category,
        "unit": unit,

        "lag_1": history[-1],
        "lag_7": history[-7],
        "lag_14": history[-14],
        "lag_28": history[-28],

        "rolling_mean_7": np.mean(recent_7),
        "rolling_mean_28": np.mean(recent_28),
        "rolling_std_7": np.std(recent_7, ddof=1),

        "day_of_week": weekday,
        "day_of_month": forecast_date.day,
        "month": forecast_date.month,
        "week_of_year": int(
            forecast_date.isocalendar().week
        ),

        "is_weekend": int(weekday in [4, 5]),

        "day_of_week_sin": np.sin(
            2 * np.pi * weekday / 7
        ),
        "day_of_week_cos": np.cos(
            2 * np.pi * weekday / 7
        ),

        "day_of_year_sin": np.sin(
            2 * np.pi * day_of_year / 365.25
        ),
        "day_of_year_cos": np.cos(
            2 * np.pi * day_of_year / 365.25
        ),
    }


def generate_forecast(horizon: int) -> pd.DataFrame:

    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)

    if not MODEL_PATH.exists():
        raise FileNotFoundError(MODEL_PATH)

    demand = pd.read_csv(
        DATA_PATH,
        parse_dates=["date"],
    )

    artifact = joblib.load(MODEL_PATH)

    model = artifact["model"]
    feature_columns = artifact["feature_columns"]

    latest_date = demand["date"].max()

    histories = {}
    product_metadata = {}

    for product_id, group in demand.groupby("product_id"):

        group = group.sort_values("date")

        if group["date"].max() != latest_date:
            raise ValueError(
                f"Incomplete history for product {product_id}"
            )

        if len(group) < 28:
            raise ValueError(
                f"Insufficient history for product {product_id}"
            )

        histories[product_id] = (
            group["quantity_sold"].astype(float).tolist()
        )

        last_row = group.iloc[-1]

        product_metadata[product_id] = {
            "category": last_row["category"],
            "unit": last_row["unit"],
        }

    forecast_rows = []

    # Generate one day at a time.
    for day_number in range(1, horizon + 1):

        forecast_date = (
            latest_date + pd.Timedelta(days=day_number)
        )

        for product_id, history in histories.items():

            metadata = product_metadata[product_id]

            features = build_features(
                product_id=product_id,
                category=metadata["category"],
                unit=metadata["unit"],
                history=history,
                forecast_date=forecast_date,
            )

            X = pd.DataFrame(
                [features],
                columns=feature_columns,
            )

            prediction = max(
                0.0,
                float(model.predict(X)[0]),
            )

            # Keep decimal predictions as expected demand.
            history.append(prediction)

            forecast_rows.append({
                "forecast_date": forecast_date.date().isoformat(),
                "days_ahead": day_number,
                "product_id": product_id,
                "category": metadata["category"],
                "unit": metadata["unit"],
                "predicted_quantity": round(prediction, 3),
            })

    return pd.DataFrame(forecast_rows)


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Generate future retail sales forecasts."
    )

    parser.add_argument(
        "--horizon",
        type=int,
        default=7,
        help="Number of future days to predict.",
    )

    args = parser.parse_args()

    if args.horizon <= 0:
        parser.error("--horizon must be greater than zero.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating future sales forecasts...")

    forecasts = generate_forecast(args.horizon)

    output_path = (
        OUTPUT_DIR / f"next_{args.horizon}_days_forecast.csv"
    )

    forecasts.to_csv(output_path, index=False)

    summary = (
        forecasts.groupby(
            ["product_id", "category", "unit"],
            as_index=False,
        )
        .agg(
            total_predicted_quantity=(
                "predicted_quantity",
                "sum",
            )
        )
        .sort_values(
            "total_predicted_quantity",
            ascending=False,
        )
    )

    print("\nBIZBUDDY BD — SALES FORECAST")
    print("=" * 45)

    print(f"Forecast period: {forecasts['forecast_date'].min()} "
          f"to {forecasts['forecast_date'].max()}")

    print(f"Products: {forecasts['product_id'].nunique()}")
    print(f"Forecast records: {len(forecasts):,}")

    print("\nTOP 5 PRODUCTS BY PREDICTED QUANTITY")

    print(summary.head(5).to_string(index=False))

    print(f"\nForecast saved: {output_path}")


if __name__ == "__main__":
    main()
