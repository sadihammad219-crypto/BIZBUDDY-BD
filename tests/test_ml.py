from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from app.services.inventory_analysis import build_inventory_risk_report
from app.services.sentiment_analysis import SentimentAnalyzer
from scripts.train_forecasting_model import calculate_metrics


ROOT = Path(__file__).resolve().parents[1]


# ---------------- Forecasting ----------------

def test_forecasting_metrics():
    metrics = calculate_metrics(
        np.array([1.0, 2.0, 3.0]),
        np.array([1.0, 1.0, 4.0]),
    )

    assert metrics["MAE"] == pytest.approx(2 / 3)
    assert metrics["RMSE"] == pytest.approx(np.sqrt(2 / 3))
    assert metrics["WAPE_pct"] == pytest.approx(100 / 3)


def test_forecasting_zero_actual_values():
    metrics = calculate_metrics(
        np.array([0.0, 0.0]),
        np.array([0.0, 1.0]),
    )

    assert np.isnan(metrics["WAPE_pct"])


def test_saved_forecasting_report_reproduces_metrics():
    predictions = pd.read_csv(
        ROOT / "reports/forecasting/test_predictions.csv"
    )
    comparison = pd.read_csv(
        ROOT / "reports/forecasting/model_comparison.csv"
    )

    assert not predictions.empty
    assert not predictions.isna().any().any()
    assert (predictions["actual_sales"] >= 0).all()

    models = {
        "Seasonal Naive": "seasonal_naive_prediction",
        "Random Forest": "random_forest_prediction",
    }

    for model_name, prediction_column in models.items():
        actual = predictions["actual_sales"].to_numpy()
        predicted = predictions[prediction_column].to_numpy()

        metrics = calculate_metrics(actual, predicted)
        saved = comparison.loc[
            comparison["model"] == model_name
        ].iloc[0]

        assert metrics["MAE"] == pytest.approx(saved["MAE"])
        assert metrics["RMSE"] == pytest.approx(saved["RMSE"])
        assert metrics["WAPE_pct"] == pytest.approx(
            saved["WAPE_pct"]
        )

    rf_wape = comparison.loc[
        comparison["model"] == "Random Forest", "WAPE_pct"
    ].iloc[0]
    baseline_wape = comparison.loc[
        comparison["model"] == "Seasonal Naive", "WAPE_pct"
    ].iloc[0]

    assert rf_wape < baseline_wape


def test_saved_forecasting_model_loads_and_predicts():
    artifact = joblib.load(
        ROOT / "models/sales_forecasting_random_forest.joblib"
    )

    assert artifact["model_type"] == "RandomForestRegressor"
    assert artifact["forecast_type"] == "rolling_one_step_ahead"
    assert artifact["target"] == "quantity_sold"
    assert len(artifact["feature_columns"]) == 19

    dataset = pd.read_csv(
        ROOT / "data/processed/forecasting_features.csv"
    )

    features = dataset[artifact["feature_columns"]].tail(5)
    predictions = artifact["model"].predict(features)

    assert len(predictions) == 5
    assert np.isfinite(predictions).all()
    assert (predictions >= 0).all()


# ---------------- Inventory risk ----------------

def make_inventory_inputs():
    product_ids = ["P_CRITICAL", "P_HIGH", "P_MEDIUM", "P_LOW"]

    stocks = {
        "P_CRITICAL": 1.0,
        "P_HIGH": 4.0,
        "P_MEDIUM": 8.0,
        "P_LOW": 20.0,
    }

    inventory = pd.DataFrame([
        {
            "product_id": product_id,
            "snapshot_date": "2026-12-01",
            "stock_on_hand": stock,
            "lead_time_days": 2,
        }
        for product_id, stock in stocks.items()
    ])

    historical_dates = pd.date_range(
        end="2026-11-30",
        periods=28,
        freq="D",
    )

    daily_demand = pd.DataFrame([
        {
            "product_id": product_id,
            "date": day,
            "quantity_sold": 4.0 if index % 2 else 0.0,
        }
        for product_id in product_ids
        for index, day in enumerate(historical_dates)
    ])

    forecast_dates = pd.date_range(
        start="2026-12-02",
        periods=5,
        freq="D",
    )

    forecasts = pd.DataFrame([
        {
            "product_id": product_id,
            "forecast_date": day,
            "days_ahead": index + 1,
            "predicted_quantity": 1.0,
        }
        for product_id in product_ids
        for index, day in enumerate(forecast_dates)
    ])

    products = pd.DataFrame([
        {
            "product_id": product_id,
            "product_name": product_id,
            "category": "Test",
            "unit": "pcs",
        }
        for product_id in product_ids
    ])

    return inventory, daily_demand, forecasts, products


def test_inventory_risk_classifies_all_four_levels():
    report = build_inventory_risk_report(
        *make_inventory_inputs()
    )

    actual = dict(zip(report["product_id"], report["risk_level"]))

    assert actual == {
        "P_CRITICAL": "CRITICAL",
        "P_HIGH": "HIGH",
        "P_MEDIUM": "MEDIUM",
        "P_LOW": "LOW",
    }


def test_inventory_risk_reorder_quantity_calculation():
    report = build_inventory_risk_report(
        *make_inventory_inputs()
    )

    expected = (
        report["target_stock"] - report["current_stock"]
    ).clip(lower=0)

    np.testing.assert_allclose(
        report["suggested_reorder_quantity"],
        expected,
        atol=0.02,
    )


def test_inventory_risk_stockout_estimation():
    report = build_inventory_risk_report(
        *make_inventory_inputs()
    ).set_index("product_id")

    critical = report.loc["P_CRITICAL"]

    assert critical["days_until_stockout"] == 1
    assert critical["estimated_stockout_date"] == "2026-12-02"

    assert pd.isna(
        report.loc["P_LOW", "estimated_stockout_date"]
    )


@pytest.mark.parametrize(
    ("review_period_days", "z_score"),
    [
        (-1, 1.645),
        (7, -1),
    ],
)
def test_inventory_risk_rejects_invalid_configuration(
    review_period_days,
    z_score,
):
    with pytest.raises(ValueError):
        build_inventory_risk_report(
            *make_inventory_inputs(),
            review_period_days=review_period_days,
            z_score=z_score,
        )


def test_inventory_risk_rejects_forecast_before_snapshot():
    inventory, demand, forecasts, products = make_inventory_inputs()
    forecasts.loc[0, "forecast_date"] = pd.Timestamp("2026-12-01")

    with pytest.raises(ValueError, match="Forecast must start after"):
        build_inventory_risk_report(
            inventory, demand, forecasts, products
        )


def test_inventory_risk_rejects_duplicate_forecasts():
    inventory, demand, forecasts, products = make_inventory_inputs()
    forecasts = pd.concat(
        [forecasts, forecasts.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate"):
        build_inventory_risk_report(
            inventory, demand, forecasts, products
        )


def test_inventory_risk_rejects_negative_forecast():
    inventory, demand, forecasts, products = make_inventory_inputs()
    forecasts.loc[0, "predicted_quantity"] = -1.0

    with pytest.raises(ValueError, match="cannot be negative"):
        build_inventory_risk_report(
            inventory, demand, forecasts, products
        )


def test_saved_inventory_report_integrity():
    report = pd.read_csv(
        ROOT / "reports/inventory/inventory_risk_report.csv"
    )

    assert len(report) == 24
    assert not report["product_id"].duplicated().any()
    assert not report.isna().any().any()
    assert (report["current_stock"] >= 0).all()
    assert report["risk_level"].isin(
        ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    ).all()

    expected_reorder = (
        report["target_stock"] - report["current_stock"]
    ).clip(lower=0)

    np.testing.assert_allclose(
        report["suggested_reorder_quantity"],
        expected_reorder,
        atol=0.02,
    )


# ---------------- Sentiment analysis ----------------

class FakeClassifier:
    def __init__(self):
        self.received_batches = []

    def classify(self, texts):
        self.received_batches.append(list(texts))

        return [
            {
                "label": "positive",
                "scores": {
                    "positive": 0.95,
                    "neutral": 0.03,
                    "negative": 0.02,
                },
            }
            for _ in texts
        ]


def make_test_analyzer(classifier, batch_size=2):
    analyzer = SentimentAnalyzer.__new__(SentimentAnalyzer)
    analyzer.batch_size = batch_size
    analyzer.classifier = classifier
    return analyzer


def test_sentiment_prediction_batching_and_normalization():
    classifier = FakeClassifier()
    analyzer = make_test_analyzer(classifier, batch_size=2)

    predictions = analyzer.predict([
        "  Good product  ",
        None,
        "Excellent service",
    ])

    assert classifier.received_batches == [
        ["Good product", ""],
        ["Excellent service"],
    ]

    assert len(predictions) == 3
    assert all(
        item["predicted_sentiment"] == "positive"
        for item in predictions
    )
    assert all(item["confidence"] == 0.95 for item in predictions)


def test_sentiment_prediction_accepts_single_string():
    analyzer = make_test_analyzer(FakeClassifier())

    predictions = analyzer.predict("Good product")

    assert len(predictions) == 1
    assert predictions[0]["model"] == (
        "CobuildX-AI/cbx-indic-sentiment-classifier-36M"
    )


def test_sentiment_prediction_count_mismatch():
    class BrokenClassifier:
        def classify(self, texts):
            return []

    analyzer = make_test_analyzer(BrokenClassifier())

    with pytest.raises(RuntimeError, match="Prediction count"):
        analyzer.predict(["Test feedback"])


def test_sentiment_rejects_invalid_batch_size():
    with pytest.raises(ValueError, match="batch_size"):
        SentimentAnalyzer(batch_size=0)


def test_saved_sentiment_report_integrity():
    report = pd.read_csv(
        ROOT / "reports/sentiment/feedback_sentiment_predictions.csv"
    )

    valid_labels = {"positive", "neutral", "negative"}

    assert len(report) == 2500
    assert not report["feedback_id"].duplicated().any()
    assert not report.isna().any().any()
    assert report["predicted_sentiment"].isin(valid_labels).all()
    assert report["synthetic_reference_label"].isin(valid_labels).all()
    assert report["confidence"].between(0, 1).all()

    agreement = (
        report["predicted_sentiment"]
        == report["synthetic_reference_label"]
    ).mean()

    assert agreement == pytest.approx(0.676)
