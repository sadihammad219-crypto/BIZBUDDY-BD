
from pathlib import Path

import pandas as pd

from app.services.sentiment_analysis import SentimentAnalyzer


ROOT_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT_DIR / "data/sample/feedback.csv"

OUTPUT_DIR = ROOT_DIR / "reports/sentiment"


def main() -> None:

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading customer feedback...")

    feedback = pd.read_csv(INPUT_PATH)

    if feedback.empty:
        raise ValueError("No customer feedback found.")

    print(f"Total feedback records: {len(feedback):,}")

    print("\nLoading multilingual sentiment model...")

    analyzer = SentimentAnalyzer(batch_size=16)

    print("Running sentiment classification...")

    predictions = analyzer.predict(
        feedback["review_text"].tolist()
    )

    prediction_df = pd.DataFrame(predictions)

    result = feedback.copy()

    # Preserve generated labels as references only.
    result = result.rename(columns={
        "sentiment_label": "synthetic_reference_label"
    })

    result["predicted_sentiment"] = (
        prediction_df["predicted_sentiment"]
    )

    result["confidence"] = prediction_df["confidence"]

    result["model"] = prediction_df["model"]

    # Save individual predictions.
    result.to_csv(
        OUTPUT_DIR / "feedback_sentiment_predictions.csv",
        index=False,
    )

    # Overall sentiment distribution.
    overall_summary = (
        result["predicted_sentiment"]
        .value_counts()
        .rename_axis("sentiment")
        .reset_index(name="feedback_count")
    )

    overall_summary.to_csv(
        OUTPUT_DIR / "sentiment_distribution.csv",
        index=False,
    )

    # Language-wise sentiment distribution.
    language_summary = (
        result.groupby(
            ["language", "predicted_sentiment"]
        )
        .size()
        .reset_index(name="feedback_count")
    )

    language_summary.to_csv(
        OUTPUT_DIR / "language_sentiment_summary.csv",
        index=False,
    )

    print("\nBIZBUDDY BD — SENTIMENT ANALYSIS")
    print("=" * 45)

    print("\nOVERALL SENTIMENT DISTRIBUTION")

    print(overall_summary.to_string(index=False))

    print("\nLANGUAGE-WISE SENTIMENT DISTRIBUTION")

    print(language_summary.to_string(index=False))

    print(f"\nReports saved: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
