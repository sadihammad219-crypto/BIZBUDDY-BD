
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


ROOT_DIR = Path(__file__).resolve().parents[1]
INPUT_DIR = ROOT_DIR / "reports" / "anomalies"
OUTPUT_DIR = INPUT_DIR


def main() -> None:
    product_path = INPUT_DIR / "product_sales_anomaly_scores.csv"
    business_path = INPUT_DIR / "business_anomaly_scores.csv"

    product = pd.read_csv(product_path, parse_dates=["date"])
    business = pd.read_csv(business_path, parse_dates=["date"])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Daily business revenue with anomaly markers.
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=business["date"],
        y=business["net_revenue"],
        mode="lines",
        name="Daily Revenue",
    ))

    flagged = business[business["is_anomaly"]]

    fig.add_trace(go.Scatter(
        x=flagged["date"],
        y=flagged["net_revenue"],
        mode="markers",
        name="Detected Anomalies",
        marker={"size": 9, "symbol": "x"},
        text=flagged["anomaly_type"],
        hovertemplate=(
            "Date: %{x}<br>"
            "Revenue: %{y:.2f} BDT<br>"
            "Anomaly: %{text}<extra></extra>"
        ),
    ))

    fig.update_layout(
        title="Daily Revenue and Detected Anomalies",
        xaxis_title="Date",
        yaxis_title="Net Revenue (BDT)",
        hovermode="x unified",
    )

    fig.write_html(
        OUTPUT_DIR / "business_anomaly_timeline.html"
    )

    # 2. Product-wise anomaly counts.
    product_anomalies = product[
        product["is_anomaly"]
    ]

    counts = (
        product_anomalies.groupby(
            ["product_name", "anomaly_type"]
        )
        .size()
        .reset_index(name="anomaly_count")
    )

    top_products = (
        product_anomalies.groupby("product_name")
        .size()
        .nlargest(10)
        .index
    )

    counts = counts[
        counts["product_name"].isin(top_products)
    ]

    fig = px.bar(
        counts,
        x="anomaly_count",
        y="product_name",
        color="anomaly_type",
        orientation="h",
        barmode="stack",
        title="Top 10 Products by Anomaly Count",
        labels={
            "anomaly_count": "Number of Anomalies",
            "product_name": "Product",
            "anomaly_type": "Anomaly Type",
        },
    )

    fig.write_html(
        OUTPUT_DIR / "product_anomaly_comparison.html"
    )

    # 3. Anomaly type distribution.
    distributions = []

    for name, frame in [
        ("Product Sales", product),
        ("Business Activity", business),
    ]:
        for anomaly_type, count in (
            frame.loc[frame["is_anomaly"], "anomaly_type"]
            .value_counts()
            .items()
        ):
            distributions.append({
                "analysis": name,
                "anomaly_type": anomaly_type,
                "count": count,
            })

    distribution_df = pd.DataFrame(distributions)

    fig = px.bar(
        distribution_df,
        x="analysis",
        y="count",
        color="anomaly_type",
        barmode="group",
        title="Anomaly Type Comparison",
        labels={
            "analysis": "Analysis Type",
            "count": "Detected Anomalies",
            "anomaly_type": "Anomaly Type",
        },
    )

    fig.write_html(
        OUTPUT_DIR / "anomaly_type_distribution.html"
    )

    print("Anomaly visualizations generated successfully.")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
