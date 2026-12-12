from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.components.charts import render_sentiment_distribution
from frontend.lib.api_client import APIError, api_get


def extract_items(payload):
    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        for key in ("items", "records", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return value

    return []


@st.cache_data(ttl=300)
def get_feedback_date_range():
    latest = api_get(
        "/api/v1/feedback",
        params={"limit": 1, "offset": 0},
    )

    if latest["total"] == 0:
        return None

    oldest = api_get(
        "/api/v1/feedback",
        params={
            "limit": 1,
            "offset": latest["total"] - 1,
        },
    )

    latest_date = pd.Timestamp(
        latest["items"][0]["feedback_date"]
    ).date()

    oldest_date = pd.Timestamp(
        oldest["items"][0]["feedback_date"]
    ).date()

    return oldest_date, latest_date


@st.cache_data(ttl=300)
def load_customer_filter_options():
    products_payload = api_get(
        "/api/v1/products",
        params={"limit": 200, "offset": 0},
    )
    summary = api_get("/api/v1/feedback/summary")

    products = []
    for item in extract_items(products_payload):
        product_id = item.get("product_id") or item.get("id")
        product_name = (
            item.get("product_name")
            or item.get("name")
            or product_id
        )

        if product_id:
            products.append({
                "product_id": product_id,
                "product_name": product_name,
            })

    return products, sorted(
        summary.get("language_distribution", {}).keys()
    )


@st.cache_data(ttl=60)
def load_customers_dashboard(
    start_date,
    end_date,
    product_id,
    language,
    sentiment,
    limit,
    offset,
):
    filters = {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "product_id": product_id,
        "language": language,
    }

    summary = api_get(
        "/api/v1/feedback/summary",
        params=filters,
    )

    feedback_params = {
        **filters,
        "limit": limit,
        "offset": offset,
        "sentiment": sentiment,
    }

    feedback = api_get(
        "/api/v1/feedback",
        params=feedback_params,
    )

    return {
        "summary": summary,
        "feedback": feedback.get("items", []),
        "total": feedback.get("total", 0),
    }


def main():
    st.title("👥 Customers Dashboard")
    st.caption(
        "Understand customer feedback through multilingual "
        "AI-powered sentiment analysis."
    )

    if st.button("Refresh Customer Data"):
        get_feedback_date_range.clear()
        load_customer_filter_options.clear()
        load_customers_dashboard.clear()
        st.rerun()

    try:
        available_dates = get_feedback_date_range()

        if available_dates is None:
            st.info("No customer feedback data available.")
            return

        products, languages = load_customer_filter_options()

    except APIError as exc:
        st.error(str(exc))
        st.info("Make sure the FastAPI backend is running.")
        return

    first_date, latest_date = available_dates

    default_start = max(
        first_date,
        latest_date - timedelta(days=29),
    )

    st.subheader("Feedback Filters")

    col1, col2 = st.columns(2)

    with col1:
        selected_range = st.date_input(
            "Feedback date range",
            value=(default_start, latest_date),
            min_value=first_date,
            max_value=latest_date,
        )

    with col2:
        product_options = [None] + [
            item["product_id"] for item in products
        ]

        selected_product = st.selectbox(
            "Product",
            options=product_options,
            format_func=lambda value: (
                "All products" if value is None else next(
                    (
                        item["product_name"]
                        for item in products
                        if item["product_id"] == value
                    ),
                    value,
                )
            ),
        )

    col1, col2 = st.columns(2)

    with col1:
        language_options = [None] + languages

        selected_language = st.selectbox(
            "Language",
            options=language_options,
            format_func=lambda value: (
                "All languages" if value is None else value.upper()
            ),
        )

    with col2:
        sentiment_options = [
            None,
            "positive",
            "neutral",
            "negative",
        ]

        selected_sentiment = st.selectbox(
            "AI-predicted sentiment (feedback records)",
            options=sentiment_options,
            format_func=lambda value: (
                "All sentiments"
                if value is None
                else value.capitalize()
            ),
        )

    if (
        not isinstance(selected_range, (tuple, list))
        or len(selected_range) != 2
    ):
        st.info("Select both a start date and an end date.")
        return

    start_date, end_date = selected_range

    if start_date > end_date:
        st.error("Start date cannot be later than end date.")
        return

    try:
        data = load_customers_dashboard(
            start_date,
            end_date,
            selected_product,
            selected_language,
            selected_sentiment,
            limit=100,
            offset=0,
        )
    except APIError as exc:
        st.error(str(exc))
        return

    summary = data["summary"]
    distribution = summary.get(
        "predicted_sentiment_distribution", {}
    )

    positive = distribution.get("positive", 0)
    neutral = distribution.get("neutral", 0)
    negative = distribution.get("negative", 0)

    predicted_total = positive + neutral + negative
    average_confidence = summary.get(
        "average_prediction_confidence"
    )

    st.divider()
    st.subheader("Customer Feedback Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Feedback",
        f"{summary.get('total_feedback', 0):,}",
    )
    col2.metric(
        "Predictions Available",
        f"{predicted_total:,}",
    )
    col3.metric(
        "Average AI Confidence",
        (
            f"{average_confidence:.1%}"
            if average_confidence is not None
            else "N/A"
        ),
    )
    col4.metric(
        "Negative Feedback",
        f"{negative:,}",
    )

    if not summary.get("predictions_available", False):
        st.warning("The sentiment prediction report is unavailable.")

    st.divider()

    st.subheader("AI-Predicted Sentiment Distribution")
    render_sentiment_distribution(summary)

    col1, col2, col3 = st.columns(3)

    col1.metric("Positive", f"{positive:,}")
    col2.metric("Neutral", f"{neutral:,}")
    col3.metric("Negative", f"{negative:,}")

    st.caption(
        "Sentiment distribution follows date, product and language "
        "filters. The sentiment selector above filters feedback "
        "records only."
    )

    st.divider()

    st.subheader("Feedback Language Distribution")

    language_distribution = summary.get(
        "language_distribution", {}
    )

    language_df = pd.DataFrame([
        {"language": language, "feedback_count": count}
        for language, count in language_distribution.items()
    ])

    if language_df.empty:
        st.info("No language distribution data available.")
    else:
        fig = px.bar(
            language_df.sort_values(
                "feedback_count",
                ascending=True,
            ),
            x="feedback_count",
            y="language",
            orientation="h",
            title="Customer Feedback by Language",
            labels={
                "feedback_count": "Number of Feedback Records",
                "language": "Language",
            },
            text="feedback_count",
        )

        fig.update_layout(
            template="plotly_white",
            yaxis_title="",
        )

        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Customer Feedback Records")

    feedback_items = data["feedback"]

    st.caption(
        f"Showing {len(feedback_items):,} of "
        f"{data['total']:,} matching records (latest first)."
    )

    if not feedback_items:
        st.info("No feedback records match the selected filters.")
        return

    feedback_df = pd.DataFrame(feedback_items)

    if "feedback_date" in feedback_df.columns:
        feedback_df["feedback_date"] = pd.to_datetime(
            feedback_df["feedback_date"],
            errors="coerce",
        )

    if "confidence" in feedback_df.columns:
        feedback_df["confidence"] = feedback_df["confidence"].apply(
            lambda value: (
                f"{float(value):.1%}"
                if pd.notna(value)
                else "N/A"
            )
        )

    display_columns = [
        "feedback_date",
        "product_id",
        "language",
        "review_text",
        "predicted_sentiment",
        "confidence",
        "synthetic_reference_label",
        "model",
    ]

    available_columns = [
        column
        for column in display_columns
        if column in feedback_df.columns
    ]

    st.dataframe(
        feedback_df[available_columns],
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        "AI-predicted sentiment and synthetic reference labels "
        "are displayed separately."
    )


main()
