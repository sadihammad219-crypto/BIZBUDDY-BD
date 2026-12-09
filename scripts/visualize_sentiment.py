from pathlib import Path

import pandas as pd
import plotly.express as px


ROOT_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT_DIR / "reports/sentiment/feedback_sentiment_predictions.csv"
OUTPUT_DIR = ROOT_DIR / "reports/sentiment"

SENTIMENT_ORDER = ["positive", "neutral", "negative"]


def load_predictions() -> pd.DataFrame:
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Prediction file not found: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH)

    required_columns = {
        "language",
        "predicted_sentiment",
        "confidence",
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("No sentiment predictions found.")

    df["confidence"] = pd.to_numeric(
        df["confidence"], errors="coerce"
    )

    if df[list(required_columns)].isna().any().any():
        raise ValueError("Missing or invalid values found in required columns.")

    unexpected = set(df["predicted_sentiment"]) - set(SENTIMENT_ORDER)

    if unexpected:
        raise ValueError(f"Unexpected sentiment labels: {unexpected}")

    if not df["confidence"].between(0, 1).all():
        raise ValueError("Confidence values must be between 0 and 1.")

    return df


def save_chart(fig, filename: str) -> None:
    output_path = OUTPUT_DIR / filename

    fig.write_html(
        output_path,
        include_plotlyjs="cdn",
    )

    print(f"Saved: {output_path.name}")


def visualize_overall_sentiment(df: pd.DataFrame) -> None:
    summary = (
        df["predicted_sentiment"]
        .value_counts()
        .reindex(SENTIMENT_ORDER, fill_value=0)
        .rename_axis("sentiment")
        .reset_index(name="feedback_count")
    )

    summary = summary[summary["feedback_count"] > 0]

    fig = px.pie(
        summary,
        names="sentiment",
        values="feedback_count",
        title="Overall Customer Sentiment Distribution",
        hole=0.45,
        category_orders={"sentiment": SENTIMENT_ORDER},
    )

    fig.update_traces(
        textposition="inside",
        textinfo="label+percent+value",
    )

    fig.update_layout(template="plotly_white")

    save_chart(fig, "overall_sentiment_distribution.html")


def visualize_language_sentiment(df: pd.DataFrame) -> None:
    summary = (
        df.groupby(
            ["language", "predicted_sentiment"]
        )
        .size()
        .reset_index(name="feedback_count")
    )

    summary["percentage"] = (
        summary["feedback_count"]
        / summary.groupby("language")["feedback_count"].transform("sum")
        * 100
    )

    fig = px.bar(
        summary,
        x="language",
        y="percentage",
        color="predicted_sentiment",
        title="Sentiment Distribution by Language",
        labels={
            "language": "Language",
            "percentage": "Feedback Percentage (%)",
            "predicted_sentiment": "Sentiment",
        },
        category_orders={
            "predicted_sentiment": SENTIMENT_ORDER,
        },
    )

    fig.update_layout(
        template="plotly_white",
        barmode="stack",
        yaxis_range=[0, 100],
    )

    save_chart(fig, "language_sentiment_comparison.html")


def visualize_confidence(df: pd.DataFrame) -> None:
    fig = px.histogram(
        df,
        x="confidence",
        color="predicted_sentiment",
        nbins=25,
        barmode="overlay",
        opacity=0.7,
        title="Model Prediction Confidence Distribution",
        labels={
            "confidence": "Prediction Confidence",
            "count": "Feedback Count",
            "predicted_sentiment": "Predicted Sentiment",
        },
        category_orders={
            "predicted_sentiment": SENTIMENT_ORDER,
        },
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_range=[0, 1],
    )

    save_chart(fig, "sentiment_confidence_distribution.html")


def visualize_negative_feedback(df: pd.DataFrame) -> None:
    data = df.assign(
        is_negative=df["predicted_sentiment"].eq("negative")
    )

    summary = (
        data.groupby("language")
        .agg(
            total_feedback=("predicted_sentiment", "size"),
            negative_feedback=("is_negative", "sum"),
        )
        .reset_index()
    )

    summary["negative_rate_pct"] = (
        summary["negative_feedback"]
        / summary["total_feedback"]
        * 100
    )

    summary = summary.sort_values(
        "negative_rate_pct",
        ascending=False,
    )

    fig = px.bar(
        summary,
        x="language",
        y="negative_rate_pct",
        text="negative_rate_pct",
        title="Negative Feedback Rate by Language",
        labels={
            "language": "Language",
            "negative_rate_pct": "Negative Feedback (%)",
        },
    )

    fig.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside",
    )

    fig.update_layout(
        template="plotly_white",
        yaxis_range=[
            0,
            min(100, max(10, summary["negative_rate_pct"].max() * 1.2)),
        ],
    )

    save_chart(fig, "negative_feedback_rate_by_language.html")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading sentiment predictions...")

    df = load_predictions()

    print(f"Total predictions: {len(df):,}")

    print("\nGenerating sentiment visualizations...")

    visualize_overall_sentiment(df)
    visualize_language_sentiment(df)
    visualize_confidence(df)
    visualize_negative_feedback(df)

    print("\nBIZBUDDY BD — SENTIMENT VISUALIZATION")
    print("=" * 45)
    print("All four visualizations generated successfully.")
    print(f"Reports directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
