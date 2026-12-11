import pandas as pd
import plotly.express as px
import streamlit as st


def render_sales_trend(items: list[dict]) -> None:
    df = pd.DataFrame(items)

    if df.empty:
        st.info("No sales trend data available.")
        return

    df["period"] = pd.to_datetime(df["period"])

    fig = px.line(
        df,
        x="period",
        y=["revenue", "gross_profit"],
        markers=True,
        title="Revenue and Gross Profit Trend",
        labels={
            "period": "Date",
            "value": "Amount (BDT)",
            "variable": "Metric",
        },
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(fig, use_container_width=True)


def render_top_products(items: list[dict]) -> None:
    df = pd.DataFrame(items)

    if df.empty:
        st.info("No product performance data available.")
        return

    df = df.sort_values("revenue", ascending=True)

    fig = px.bar(
        df,
        x="revenue",
        y="product_name",
        orientation="h",
        title="Top Performing Products",
        labels={
            "revenue": "Net Revenue (BDT)",
            "product_name": "Product",
        },
        hover_data=["gross_profit", "gross_margin_pct"],
    )

    fig.update_layout(
        template="plotly_white",
        yaxis_title="",
    )

    st.plotly_chart(fig, use_container_width=True)


def render_category_performance(items: list[dict]) -> None:
    df = pd.DataFrame(items)

    if df.empty:
        st.info("No category data available.")
        return

    fig = px.bar(
        df.sort_values("revenue", ascending=True),
        x="revenue",
        y="category",
        orientation="h",
        title="Revenue by Category",
        labels={
            "revenue": "Net Revenue (BDT)",
            "category": "Category",
        },
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(fig, use_container_width=True)


def render_inventory_risks(items: list[dict]) -> None:
    if not items:
        st.info("No inventory risk records available.")
        return

    levels = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

    counts = (
        pd.Series([item["risk_level"] for item in items])
        .value_counts()
        .reindex(levels, fill_value=0)
        .rename_axis("risk_level")
        .reset_index(name="products")
    )

    fig = px.bar(
        counts,
        x="risk_level",
        y="products",
        title="Inventory Risk Distribution",
        labels={
            "risk_level": "Risk Level",
            "products": "Number of Products",
        },
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(fig, use_container_width=True)


def render_sentiment_distribution(summary: dict) -> None:
    distribution = summary.get(
        "predicted_sentiment_distribution", {}
    )

    df = pd.DataFrame([
        {"sentiment": label, "feedback_count": count}
        for label, count in distribution.items()
        if count > 0
    ])

    if df.empty:
        st.info("No sentiment prediction data available.")
        return

    fig = px.pie(
        df,
        names="sentiment",
        values="feedback_count",
        title="AI-Predicted Customer Sentiment",
        hole=0.45,
    )

    fig.update_traces(
        textposition="inside",
        textinfo="label+percent",
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(fig, use_container_width=True)
