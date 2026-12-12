from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = {
    "data/sample/products.csv": {
        "product_id", "product_name", "category", "unit",
    },
    "data/sample/sales.csv": {
        "sale_id", "transaction_id", "transaction_date",
        "product_id", "quantity", "unit_price",
    },
    "data/sample/inventory.csv": {
        "product_id", "snapshot_date", "stock_on_hand",
    },
    "data/sample/feedback.csv": {
        "feedback_id", "product_id", "review_text", "language",
    },
    "data/processed/business_metrics.csv": {"metric", "value"},
    "data/processed/daily_sales.csv": {
        "sale_date", "revenue", "gross_profit",
    },
    "data/processed/monthly_sales.csv": {
        "month", "revenue", "gross_profit",
    },
    "data/processed/product_performance.csv": {
        "product_id", "product_name", "revenue",
    },
    "data/processed/category_performance.csv": {
        "category", "revenue", "gross_profit",
    },
    "data/processed/daily_product_demand.csv": {
        "product_id", "date", "quantity_sold",
    },
    "reports/forecasting/next_30_days_forecast.csv": {
        "forecast_date", "days_ahead",
        "product_id", "predicted_quantity",
    },
    "reports/sentiment/feedback_sentiment_predictions.csv": {
        "feedback_id", "predicted_sentiment", "confidence", "model",
    },
}


def main():
    frames = {}

    for relative_path, required_columns in REQUIRED_FILES.items():
        path = ROOT / relative_path

        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing or empty artifact: {relative_path}")

        frame = pd.read_csv(path)

        if frame.empty:
            raise SystemExit(f"Empty dataset: {relative_path}")

        missing = required_columns - set(frame.columns)

        if missing:
            raise SystemExit(
                f"{relative_path} missing columns: {sorted(missing)}"
            )

        frames[relative_path] = frame
        print(f"PASS  {relative_path}: {len(frame):,} records")

    products = frames["data/sample/products.csv"]
    feedback = frames["data/sample/feedback.csv"]
    forecast = frames[
        "reports/forecasting/next_30_days_forecast.csv"
    ]
    sentiment = frames[
        "reports/sentiment/feedback_sentiment_predictions.csv"
    ]

    product_ids = set(products["product_id"])

    if len(product_ids) != 24:
        raise SystemExit("Expected exactly 24 products in sample dataset.")

    if products["product_id"].duplicated().any():
        raise SystemExit("Duplicate product IDs found.")

    if set(forecast["product_id"]) != product_ids:
        raise SystemExit("Forecast product IDs do not match sample products.")

    forecast_days = pd.to_numeric(
        forecast["days_ahead"], errors="coerce"
    )

    if forecast_days.isna().any() or set(forecast_days) != set(range(1, 31)):
        raise SystemExit("Forecast must cover days 1 through 30.")

    if (pd.to_numeric(forecast["predicted_quantity"]) < 0).any():
        raise SystemExit("Negative forecast quantities found.")

    if len(sentiment) != len(feedback):
        raise SystemExit("Sentiment predictions do not match feedback count.")

    if sentiment["feedback_id"].duplicated().any():
        raise SystemExit("Duplicate sentiment feedback IDs found.")

    if set(sentiment["feedback_id"]) != set(feedback["feedback_id"]):
        raise SystemExit("Sentiment prediction IDs do not match feedback IDs.")

    allowed_sentiments = {"positive", "negative", "neutral"}

    if not set(sentiment["predicted_sentiment"]).issubset(
        allowed_sentiments
    ):
        raise SystemExit("Invalid sentiment labels found.")

    confidence = pd.to_numeric(sentiment["confidence"], errors="coerce")

    if confidence.isna().any() or not confidence.between(0, 1).all():
        raise SystemExit("Invalid sentiment confidence values found.")

    print("\nAll deployment artifacts validated successfully.")
    print(f"Products: {len(product_ids)}")
    print(f"Forecast records: {len(forecast):,}")
    print(f"Sentiment predictions: {len(sentiment):,}")


if __name__ == "__main__":
    main()
