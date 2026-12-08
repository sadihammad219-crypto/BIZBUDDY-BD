
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT_DIR / "data/processed/forecasting_features.csv"
MODEL_DIR = ROOT_DIR / "models"
REPORT_DIR = ROOT_DIR / "reports/forecasting"

TARGET = "quantity_sold"

CATEGORICAL_FEATURES = [
    "product_id",
    "category",
    "unit",
]

NUMERIC_FEATURES = [
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28",
    "rolling_std_7",
    "day_of_week",
    "day_of_month",
    "month",
    "week_of_year",
    "is_weekend",
    "day_of_week_sin",
    "day_of_week_cos",
    "day_of_year_sin",
    "day_of_year_cos",
]

FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def load_data() -> pd.DataFrame:
    """Load the prepared forecasting dataset."""

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Forecasting dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])

    required_columns = FEATURES + [TARGET, "date"]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise ValueError("Forecasting dataset is empty.")

    if df[required_columns].isnull().any().any():
        raise ValueError(
            "Required forecasting features contain missing values."
        )

    if (df[TARGET] < 0).any():
        raise ValueError("Sales target cannot be negative.")

    return df.sort_values("date").reset_index(drop=True)


def chronological_split(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Reserve the final 90 calendar days for testing."""

    last_date = df["date"].max()

    test_start = last_date - pd.Timedelta(days=89)

    train = df[df["date"] < test_start].copy()
    test = df[df["date"] >= test_start].copy()

    if train.empty or test.empty:
        raise ValueError(
            "Insufficient data for chronological train-test split."
        )

    return train, test, test_start


def calculate_metrics(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> dict[str, float]:
    """Calculate regression evaluation metrics."""

    errors = actual - predicted

    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    total_actual = np.sum(np.abs(actual))

    wape = (
        np.sum(np.abs(errors)) / total_actual * 100
        if total_actual > 0
        else float("nan")
    )

    return {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "WAPE_pct": float(wape),
    }


def build_model() -> Pipeline:
    """Build the preprocessing and Random Forest pipeline."""

    preprocessing = ColumnTransformer(
        transformers=[
            (
                "categorical",
                Pipeline([
                    (
                        "imputer",
                        SimpleImputer(strategy="most_frequent"),
                    ),
                    (
                        "encoder",
                        OneHotEncoder(handle_unknown="ignore"),
                    ),
                ]),
                CATEGORICAL_FEATURES,
            ),
            (
                "numerical",
                Pipeline([
                    (
                        "imputer",
                        SimpleImputer(strategy="median"),
                    ),
                ]),
                NUMERIC_FEATURES,
            ),
        ],
        remainder="drop",
    )

    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=16,
        min_samples_leaf=2,
        max_features=1.0,
        random_state=42,
        n_jobs=-1,
    )

    return Pipeline([
        ("preprocessing", preprocessing),
        ("regressor", model),
    ])


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading forecasting dataset...")

    df = load_data()

    train, test, test_start = chronological_split(df)

    X_train = train[FEATURES]
    y_train = train[TARGET].to_numpy()

    X_test = test[FEATURES]
    y_test = test[TARGET].to_numpy()

    print("\nTRAINING DATA")
    print(f"Records: {len(train):,}")
    print(f"Period:  {train['date'].min().date()} to "
          f"{train['date'].max().date()}")

    print("\nTEST DATA")
    print(f"Records: {len(test):,}")
    print(f"Period:  {test_start.date()} to "
          f"{test['date'].max().date()}")

    # Model 1: Seasonal Naive baseline.
    print("\nEvaluating Seasonal Naive baseline...")

    baseline_predictions = test["lag_7"].to_numpy()

    baseline_metrics = calculate_metrics(
        y_test,
        baseline_predictions,
    )

    # Model 2: Random Forest.
    print("\nTraining Random Forest Regressor...")

    model = build_model()

    model.fit(X_train, y_train)

    print("Generating Random Forest predictions...")

    rf_predictions = np.maximum(
        model.predict(X_test),
        0,
    )

    rf_metrics = calculate_metrics(
        y_test,
        rf_predictions,
    )

    # Compare model performances.
    metrics_df = pd.DataFrame([
        {
            "model": "Seasonal Naive",
            **baseline_metrics,
        },
        {
            "model": "Random Forest",
            **rf_metrics,
        },
    ])

    metrics_df.to_csv(
        REPORT_DIR / "model_comparison.csv",
        index=False,
    )

    # Save individual test predictions.
    predictions = test[
        ["date", "product_id", TARGET, "lag_7"]
    ].copy()

    predictions = predictions.rename(columns={
        TARGET: "actual_sales",
        "lag_7": "seasonal_naive_prediction",
    })

    predictions["random_forest_prediction"] = rf_predictions

    predictions.to_csv(
        REPORT_DIR / "test_predictions.csv",
        index=False,
    )

    # Save trained model and its metadata.
    model_artifact = {
        "model": model,
        "feature_columns": FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "target": TARGET,
        "training_end_date": train["date"].max().isoformat(),
        "test_start_date": test_start.isoformat(),
        "model_type": "RandomForestRegressor",
        "forecast_type": "rolling_one_step_ahead",
    }

    joblib.dump(
        model_artifact,
        MODEL_DIR / "sales_forecasting_random_forest.joblib",
    )

    print("\nMODEL EVALUATION RESULTS")
    print("=" * 50)

    print(metrics_df.to_string(index=False))

    print("\nForecasting model saved successfully.")
    print(f"Model: {MODEL_DIR / 'sales_forecasting_random_forest.joblib'}")
    print(f"Reports: {REPORT_DIR}")


if __name__ == "__main__":
    main()
