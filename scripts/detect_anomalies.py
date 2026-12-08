
from pathlib import Path

import joblib
import pandas as pd

from app.services.anomaly_detection import (
    detect_business_anomalies,
    detect_product_sales_anomalies,
)

from app.services.data_ingestion import load_retail_dataset


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data" / "sample"

PROCESSED_DIR = ROOT_DIR / "data" / "processed"

MODEL_DIR = ROOT_DIR / "models"

OUTPUT_DIR = ROOT_DIR / "reports" / "anomalies"


def calculate_summary(
    report: pd.DataFrame,
    report_name: str,
) -> dict:

    return {
        "analysis": report_name,
        "total_observations": len(report),
        "anomalies_detected": int(
            report["is_anomaly"].sum()
        ),
        "anomaly_rate_pct": round(
            report["is_anomaly"].mean() * 100,
            2,
        ),
        "spikes": int(
            (report["anomaly_type"] == "SPIKE").sum()
        ),
        "drops": int(
            (report["anomaly_type"] == "DROP").sum()
        ),
        "unusual_patterns": int(
            (report["anomaly_type"] == "UNUSUAL_PATTERN").sum()
        ),
    }


def main() -> None:

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading retail datasets...")

    dataset = load_retail_dataset(DATA_DIR)

    daily_demand = pd.read_csv(
        PROCESSED_DIR / "daily_product_demand.csv",
        parse_dates=["date"],
    )

    print("\nDetecting product-level anomalies...")

    product_report, product_model = (
        detect_product_sales_anomalies(
            daily_demand=daily_demand,
            products=dataset.products,
            contamination=0.02,
        )
    )

    print("Detecting business-level anomalies...")

    business_report, business_model = (
        detect_business_anomalies(
            sales=dataset.sales,
            contamination=0.02,
        )
    )

    # Save all observation scores.
    product_report.to_csv(
        OUTPUT_DIR / "product_sales_anomaly_scores.csv",
        index=False,
    )

    business_report.to_csv(
        OUTPUT_DIR / "business_anomaly_scores.csv",
        index=False,
    )

    # Save only flagged anomalies.
    product_anomalies = product_report[
        product_report["is_anomaly"]
    ].copy()

    business_anomalies = business_report[
        business_report["is_anomaly"]
    ].copy()

    product_anomalies.to_csv(
        OUTPUT_DIR / "product_sales_anomalies.csv",
        index=False,
    )

    business_anomalies.to_csv(
        OUTPUT_DIR / "business_anomalies.csv",
        index=False,
    )

    # Save model artifacts.
    joblib.dump(
        {
            "model": product_model,
            "contamination": 0.02,
            "algorithm": "IsolationForest",
            "random_state": 42,
        },
        MODEL_DIR / "product_sales_anomaly_detector.joblib",
    )

    joblib.dump(
        {
            "model": business_model,
            "contamination": 0.02,
            "algorithm": "IsolationForest",
            "random_state": 42,
        },
        MODEL_DIR / "business_anomaly_detector.joblib",
    )

    # Save summary.
    summary = pd.DataFrame([
        calculate_summary(
            product_report,
            "Product-level sales",
        ),
        calculate_summary(
            business_report,
            "Daily business activity",
        ),
    ])

    summary.to_csv(
        OUTPUT_DIR / "anomaly_summary.csv",
        index=False,
    )

    print("\nBIZBUDDY BD — ANOMALY DETECTION")
    print("=" * 50)

    print("\nANOMALY SUMMARY")

    print(summary.to_string(index=False))

    print("\nTOP PRODUCT-LEVEL ANOMALIES")

    print(
        product_anomalies[
            [
                "date",
                "product_name",
                "quantity_sold",
                "sales_rolling_mean_7",
                "anomaly_type",
                "anomaly_score",
            ]
        ]
        .sort_values("anomaly_score", ascending=False)
        .head(10)
        .to_string(index=False)
    )

    print("\nTOP BUSINESS-LEVEL ANOMALIES")

    print(
        business_anomalies[
            [
                "date",
                "net_revenue",
                "transactions",
                "units_sold",
                "anomaly_type",
                "anomaly_score",
            ]
        ]
        .sort_values("anomaly_score", ascending=False)
        .head(10)
        .to_string(index=False)
    )

    print(f"\nReports saved: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
