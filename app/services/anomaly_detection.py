
from __future__ import annotations

import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add cyclical calendar features."""

    df = df.copy()

    weekday = df["date"].dt.dayofweek
    day_of_year = df["date"].dt.dayofyear

    df["day_of_week_sin"] = np.sin(
        2 * np.pi * weekday / 7
    )
    df["day_of_week_cos"] = np.cos(
        2 * np.pi * weekday / 7
    )

    df["day_of_year_sin"] = np.sin(
        2 * np.pi * day_of_year / 365.25
    )
    df["day_of_year_cos"] = np.cos(
        2 * np.pi * day_of_year / 365.25
    )

    return df


def add_rolling_features(
    df: pd.DataFrame,
    value_column: str,
    prefix: str,
    group_column: str | None = None,
) -> pd.DataFrame:
    """Calculate rolling statistics using previous observations only."""

    df = df.copy()

    for window in [7, 28]:

        if group_column:
            grouped = df.groupby(group_column)[value_column]

            mean = grouped.transform(
                lambda s: s.shift(1).rolling(
                    window,
                    min_periods=window,
                ).mean()
            )

            std = grouped.transform(
                lambda s: s.shift(1).rolling(
                    window,
                    min_periods=window,
                ).std()
            )

        else:
            shifted = df[value_column].shift(1)

            mean = shifted.rolling(
                window,
                min_periods=window,
            ).mean()

            std = shifted.rolling(
                window,
                min_periods=window,
            ).std()

        df[f"{prefix}_rolling_mean_{window}"] = mean
        df[f"{prefix}_rolling_std_{window}"] = std

        df[f"{prefix}_log_ratio_{window}"] = np.log(
            (df[value_column] + 1) / (mean + 1)
        ).clip(-5, 5)

        denominator = std.clip(lower=1.0)

        df[f"{prefix}_zscore_{window}"] = (
            (df[value_column] - mean) / denominator
        ).clip(-10, 10)

    df[f"{prefix}_cv_7"] = (
        df[f"{prefix}_rolling_std_7"]
        / (df[f"{prefix}_rolling_mean_7"].abs() + 1)
    ).clip(0, 5)

    return df


def fit_and_score_anomalies(
    df: pd.DataFrame,
    feature_columns: list[str],
    value_column: str,
    baseline_column: str,
    contamination: float = 0.02,
) -> tuple[pd.DataFrame, Pipeline]:
    """Fit Isolation Forest and identify unusual observations."""

    if not 0 < contamination <= 0.5:
        raise ValueError(
            "Contamination must be greater than 0 and at most 0.5."
        )

    if len(df) < 100:
        raise ValueError(
            "Insufficient observations for anomaly detection."
        )

    if not np.isfinite(
        df[feature_columns].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Anomaly features contain non-finite values."
        )

    model = Pipeline([
        ("scaler", StandardScaler()),
        (
            "detector",
            IsolationForest(
                n_estimators=300,
                max_samples="auto",
                contamination=contamination,
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ])

    X = df[feature_columns]

    model.fit(X)

    predictions = model.predict(X)
    decision_scores = model.decision_function(X)

    result = df.copy()

    result["anomaly_score"] = -decision_scores
    result["is_anomaly"] = predictions == -1

    is_anomaly = result["is_anomaly"]

    spike = (
        is_anomaly
        & (result[value_column] > result[baseline_column])
    )

    drop = (
        is_anomaly
        & (result[value_column] < result[baseline_column])
    )

    result["anomaly_type"] = np.select(
        [spike, drop],
        ["SPIKE", "DROP"],
        default=np.where(
            is_anomaly,
            "UNUSUAL_PATTERN",
            "NORMAL",
        ),
    )

    return result, model


def detect_product_sales_anomalies(
    daily_demand: pd.DataFrame,
    products: pd.DataFrame,
    contamination: float = 0.02,
) -> tuple[pd.DataFrame, Pipeline]:
    """Detect unusual daily sales for individual products."""

    required = {
        "product_id",
        "date",
        "quantity_sold",
    }

    missing = required - set(daily_demand.columns)

    if missing:
        raise ValueError(
            f"Daily demand missing columns: {sorted(missing)}"
        )

    df = daily_demand.copy()

    df["date"] = pd.to_datetime(df["date"])
    df["quantity_sold"] = pd.to_numeric(
        df["quantity_sold"],
        errors="raise",
    )

    if (df["quantity_sold"] < 0).any():
        raise ValueError("Sales quantity cannot be negative.")

    df = df.sort_values(
        ["product_id", "date"]
    ).reset_index(drop=True)

    df = add_rolling_features(
        df,
        value_column="quantity_sold",
        prefix="sales",
        group_column="product_id",
    )

    df = add_calendar_features(df)

    feature_columns = [
        "sales_log_ratio_7",
        "sales_log_ratio_28",
        "sales_zscore_7",
        "sales_zscore_28",
        "sales_cv_7",
        "day_of_week_sin",
        "day_of_week_cos",
        "day_of_year_sin",
        "day_of_year_cos",
    ]

    baseline_column = "sales_rolling_mean_7"

    required_features = feature_columns + [baseline_column]

    df = df.dropna(
        subset=required_features
    ).reset_index(drop=True)

    report, model = fit_and_score_anomalies(
        df=df,
        feature_columns=feature_columns,
        value_column="quantity_sold",
        baseline_column=baseline_column,
        contamination=contamination,
    )

    report = report.merge(
        products[
            ["product_id", "product_name", "category", "unit"]
        ],
        on="product_id",
        how="left",
        validate="many_to_one",
    )

    report = report.sort_values(
        ["is_anomaly", "anomaly_score"],
        ascending=[False, False],
    ).reset_index(drop=True)

    return report, model


def build_daily_business_activity(
    sales: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate daily revenue and business activity."""

    df = sales.copy()

    df["date"] = (
        pd.to_datetime(df["transaction_date"])
        .dt.normalize()
    )

    df["net_revenue"] = (
        df["quantity"] * df["unit_price"]
        - df["discount_amount"]
    )

    df["cost_of_goods_sold"] = (
        df["quantity"] * df["unit_cost"]
    )

    df["gross_profit"] = (
        df["net_revenue"] - df["cost_of_goods_sold"]
    )

    daily = (
        df.groupby("date", as_index=False)
        .agg(
            net_revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            units_sold=("quantity", "sum"),
            transactions=("transaction_id", "nunique"),
        )
    )

    # Ensure every calendar day is represented.
    all_dates = pd.date_range(
        daily["date"].min(),
        daily["date"].max(),
        freq="D",
    )

    daily = (
        daily.set_index("date")
        .reindex(all_dates, fill_value=0)
        .rename_axis("date")
        .reset_index()
    )

    daily["date"] = pd.to_datetime(daily["date"])

    return daily


def detect_business_anomalies(
    sales: pd.DataFrame,
    contamination: float = 0.02,
) -> tuple[pd.DataFrame, Pipeline]:
    """Detect abnormal changes in daily business activity."""

    df = build_daily_business_activity(sales)

    df = add_rolling_features(
        df,
        value_column="net_revenue",
        prefix="revenue",
    )

    # Additional transaction and sales volume features.
    df = add_rolling_features(
        df,
        value_column="transactions",
        prefix="transactions",
    )

    df = add_rolling_features(
        df,
        value_column="units_sold",
        prefix="units",
    )

    df = add_calendar_features(df)

    feature_columns = [
        "revenue_log_ratio_7",
        "revenue_log_ratio_28",
        "revenue_zscore_7",
        "revenue_zscore_28",
        "transactions_log_ratio_7",
        "units_log_ratio_7",
        "day_of_week_sin",
        "day_of_week_cos",
        "day_of_year_sin",
        "day_of_year_cos",
    ]

    baseline_column = "revenue_rolling_mean_7"

    df = df.dropna(
        subset=feature_columns + [baseline_column]
    ).reset_index(drop=True)

    report, model = fit_and_score_anomalies(
        df=df,
        feature_columns=feature_columns,
        value_column="net_revenue",
        baseline_column=baseline_column,
        contamination=contamination,
    )

    report = report.sort_values(
        "date"
    ).reset_index(drop=True)

    return report, model
