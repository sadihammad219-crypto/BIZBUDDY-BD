from __future__ import annotations

import csv
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

from app.services.database import DEFAULT_DATABASE_PATH


ROOT_DIR = Path(__file__).resolve().parents[2]

PREDICTION_PATH = (
    ROOT_DIR / "reports/sentiment/feedback_sentiment_predictions.csv"
)

ALLOWED_SENTIMENTS = {"positive", "negative", "neutral"}


@contextmanager
def _database_connection() -> Iterator[sqlite3.Connection]:
    if not DEFAULT_DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"Database not found: {DEFAULT_DATABASE_PATH}"
        )

    connection = sqlite3.connect(DEFAULT_DATABASE_PATH, timeout=5)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
    finally:
        connection.close()


def _load_predictions() -> dict[str, dict]:
    if not PREDICTION_PATH.is_file():
        return {}

    predictions = {}

    with PREDICTION_PATH.open(
        encoding="utf-8",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        required = {
            "feedback_id",
            "predicted_sentiment",
            "confidence",
            "model",
        }

        missing = required - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Sentiment report missing columns: {sorted(missing)}"
            )

        for row in reader:
            feedback_id = row["feedback_id"]

            if not feedback_id or feedback_id in predictions:
                raise ValueError(
                    f"Invalid or duplicate feedback ID: {feedback_id}"
                )

            sentiment = row["predicted_sentiment"]

            if sentiment not in ALLOWED_SENTIMENTS:
                raise ValueError(
                    f"Invalid predicted sentiment: {sentiment}"
                )

            confidence = float(row["confidence"])

            if not 0 <= confidence <= 1:
                raise ValueError(
                    f"Invalid confidence for {feedback_id}"
                )

            predictions[feedback_id] = {
                "predicted_sentiment": sentiment,
                "confidence": confidence,
                "model": row["model"],
            }

    return predictions


def _build_filters(
    product_id: str | None = None,
    language: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[str, list]:
    conditions = []
    parameters = []

    if product_id is not None:
        conditions.append("product_id = ?")
        parameters.append(product_id)

    if language is not None:
        conditions.append("language = ?")
        parameters.append(language)

    if start_date is not None:
        conditions.append("feedback_date >= ?")
        parameters.append(start_date.isoformat())

    if end_date is not None:
        conditions.append(
            "feedback_date < date(?, '+1 day')"
        )
        parameters.append(end_date.isoformat())

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, parameters


def _fetch_feedback(
    product_id: str | None = None,
    language: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[dict]:
    where_clause, parameters = _build_filters(
        product_id,
        language,
        start_date,
        end_date,
    )

    with _database_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT
                feedback_id,
                feedback_date,
                product_id,
                review_text,
                language,
                sentiment_label AS synthetic_reference_label
            FROM feedback
            {where_clause}
            ORDER BY feedback_date DESC, feedback_id DESC
            """,
            parameters,
        ).fetchall()

    predictions = _load_predictions()

    results = []

    for row in rows:
        item = dict(row)

        prediction = predictions.get(item["feedback_id"], {})

        item.update({
            "predicted_sentiment": prediction.get("predicted_sentiment"),
            "confidence": prediction.get("confidence"),
            "model": prediction.get("model"),
        })

        results.append(item)

    return results


def list_feedback(
    limit: int = 50,
    offset: int = 0,
    product_id: str | None = None,
    language: str | None = None,
    sentiment: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[list[dict], int]:

    if sentiment is not None:
        if not PREDICTION_PATH.is_file():
            raise FileNotFoundError("Sentiment prediction report not found.")

        if sentiment not in ALLOWED_SENTIMENTS:
            raise ValueError("Invalid predicted sentiment.")

    records = _fetch_feedback(
        product_id=product_id,
        language=language,
        start_date=start_date,
        end_date=end_date,
    )

    if sentiment is not None:
        records = [
            item for item in records
            if item["predicted_sentiment"] == sentiment
        ]

    total = len(records)

    return records[offset:offset + limit], total


def get_feedback(feedback_id: str) -> dict | None:
    records = _fetch_feedback()

    return next(
        (
            item for item in records
            if item["feedback_id"] == feedback_id
        ),
        None,
    )


def get_feedback_summary(
    product_id: str | None = None,
    language: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    records = _fetch_feedback(
        product_id=product_id,
        language=language,
        start_date=start_date,
        end_date=end_date,
    )

    language_counts = {}
    reference_counts = {}
    predicted_counts = []
    confidences = []

    for item in records:
        lang = item["language"]
        language_counts[lang] = language_counts.get(lang, 0) + 1

        reference = item["synthetic_reference_label"]

        if reference is not None:
            reference_counts[reference] = (
                reference_counts.get(reference, 0) + 1
            )

        prediction = item["predicted_sentiment"]

        if prediction is not None:
            predicted_counts.append(prediction)

            if item["confidence"] is not None:
                confidences.append(item["confidence"])

    predicted_distribution = {
        sentiment: predicted_counts.count(sentiment)
        for sentiment in sorted(ALLOWED_SENTIMENTS)
    }

    return {
        "total_feedback": len(records),
        "language_distribution": language_counts,
        "synthetic_reference_distribution": reference_counts,
        "predicted_sentiment_distribution": predicted_distribution,
        "average_prediction_confidence": (
            round(sum(confidences) / len(confidences), 4)
            if confidences else None
        ),
        "predictions_available": PREDICTION_PATH.is_file(),
    }
