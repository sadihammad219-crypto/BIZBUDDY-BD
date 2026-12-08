
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from app.services.data_ingestion import load_retail_dataset


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "sample"
OUTPUT_DIR = ROOT_DIR / "data" / "processed"


def build_daily_demand(
    sales: pd.DataFrame,
    products: pd.DataFrame,
) -> pd.DataFrame:
    """Create a complete daily sales history for every product."""

    sales = sales.copy()

    sales["date"] = sales["transaction_date"].dt.normalize()

    daily_sales = (
        sales.groupby(
            ["product_id", "date"],
            as_index=False,
        )
        .agg(
            quantity_sold=("quantity", "sum"),
        )
    )

    start_date = daily_sales["date"].min()
    end_date = daily_sales["date"].max()

    all_dates = pd.date_range(
        start=start_date,
        end=end_date,
        freq="D",
    )

    product_ids = products["product_id"].tolist()

    # Create one row for every product and every calendar day.
    complete_grid = pd.MultiIndex.from_product(
        [product_ids, all_dates],
        names=["product_id", "date"],
    ).to_frame(index=False)

    demand = complete_grid.merge(
        daily_sales,
        on=["product_id", "date"],
        how="left",
        validate="one_to_one",
    )

    # A missing sales record means zero observed sales.
    demand["quantity_sold"] = (
        demand["quantity_sold"]
        .fillna(0)
        .astype(float)
    )

    demand = demand.merge(
        products[["product_id", "category", "unit"]],
        on="product_id",
        how="left",
        validate="many_to_one",
    )

    return demand.sort_values(
        ["product_id", "date"]
    ).reset_index(drop=True)


def create_forecasting_features(
    demand: pd.DataFrame,
) -> pd.DataFrame:
    """Generate historical and calendar-based ML features."""

    df = demand.copy()

    df = df.sort_values(
        ["product_id", "date"]
    ).reset_index(drop=True)

    # Calendar features.
    df["day_of_week"] = df["date"].dt.dayofweek
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month

    df["week_of_year"] = (
        df["date"].dt.isocalendar().week.astype(int)
    )

    # Bangladesh weekend: Friday and Saturday.
    df["is_weekend"] = (
        df["day_of_week"].isin([4, 5]).astype(int)
    )

    # Cyclical calendar features.
    df["day_of_week_sin"] = np.sin(
        2 * np.pi * df["day_of_week"] / 7
    )

    df["day_of_week_cos"] = np.cos(
        2 * np.pi * df["day_of_week"] / 7
    )

    day_of_year = df["date"].dt.dayofyear

    df["day_of_year_sin"] = np.sin(
        2 * np.pi * day_of_year / 365.25
    )

    df["day_of_year_cos"] = np.cos(
        2 * np.pi * day_of_year / 365.25
    )

    grouped = df.groupby("product_id")["quantity_sold"]

    # Historical demand features.
    for lag in [1, 7, 14, 28]:
        df[f"lag_{lag}"] = grouped.shift(lag)

    # Rolling statistics: shift first to prevent leakage.
    for window in [7, 28]:
        df[f"rolling_mean_{window}"] = (
            df.groupby("product_id")["quantity_sold"]
            .transform(
                lambda series: (
                    series.shift(1)
                    .rolling(window=window, min_periods=window)
                    .mean()
                )
            )
        )

    df["rolling_std_7"] = (
        df.groupby("product_id")["quantity_sold"]
        .transform(
            lambda series: (
                series.shift(1)
                .rolling(window=7, min_periods=7)
                .std()
            )
        )
    )

    # First 28 days do not contain enough historical information.
    feature_columns = [
        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",
        "rolling_mean_7",
        "rolling_mean_28",
        "rolling_std_7",
    ]

    features = df.dropna(
        subset=feature_columns
    ).copy()

    return features.reset_index(drop=True)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading validated retail datasets...")

    dataset = load_retail_dataset(DATA_DIR)

    print("Building daily product demand...")

    daily_demand = build_daily_demand(
        dataset.sales,
        dataset.products,
    )

    print("Engineering forecasting features...")

    features = create_forecasting_features(
        daily_demand
    )

    daily_demand.to_csv(
        OUTPUT_DIR / "daily_product_demand.csv",
        index=False,
    )

    features.to_csv(
        OUTPUT_DIR / "forecasting_features.csv",
        index=False,
    )

    print("\nForecasting dataset preparation complete.")
    print("-" * 45)

    print(f"Products: {daily_demand['product_id'].nunique():,}")
    print(f"Daily observations: {len(daily_demand):,}")
    print(f"ML feature records: {len(features):,}")
    print(f"Feature columns: {len(features.columns):,}")
    print(
        f"Date range: {daily_demand['date'].min().date()} "
        f"to {daily_demand['date'].max().date()}"
    )

    print(f"\nOutput directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
