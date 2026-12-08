
from pathlib import Path

import pandas as pd

from app.services.data_ingestion import load_retail_dataset
from app.services.inventory_analysis import build_inventory_risk_report


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data" / "sample"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

FORECAST_PATH = (
    ROOT_DIR
    / "reports"
    / "forecasting"
    / "next_30_days_forecast.csv"
)

OUTPUT_DIR = ROOT_DIR / "reports" / "inventory"


def main() -> None:

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading retail datasets...")

    dataset = load_retail_dataset(DATA_DIR)

    inventory = dataset.inventory

    daily_demand = pd.read_csv(
        PROCESSED_DIR / "daily_product_demand.csv",
        parse_dates=["date"],
    )

    if not FORECAST_PATH.exists():
        raise FileNotFoundError(
            f"Forecast not found: {FORECAST_PATH}"
        )

    forecasts = pd.read_csv(
        FORECAST_PATH,
        parse_dates=["forecast_date"],
    )

    print("Analyzing inventory risk...")

    report = build_inventory_risk_report(
        inventory=inventory,
        daily_demand=daily_demand,
        forecasts=forecasts,
        products=dataset.products,
        review_period_days=7,
        z_score=1.645,
    )

    output_path = OUTPUT_DIR / "inventory_risk_report.csv"

    report.to_csv(output_path, index=False)

    print("\nBIZBUDDY BD — INVENTORY RISK REPORT")
    print("=" * 55)

    print("\nRISK DISTRIBUTION")

    print(
        report["risk_level"]
        .value_counts()
        .reindex(
            ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nPRODUCTS REQUIRING ATTENTION")

    print(
        report[
            [
                "product_name",
                "current_stock",
                "reorder_point",
                "estimated_stockout_date",
                "suggested_reorder_quantity",
                "risk_level",
            ]
        ]
        .head(10)
        .to_string(index=False)
    )

    print(f"\nReport saved: {output_path}")


if __name__ == "__main__":
    main()
