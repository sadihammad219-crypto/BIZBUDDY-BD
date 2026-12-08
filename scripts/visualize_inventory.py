
from pathlib import Path

import pandas as pd
import plotly.express as px


ROOT_DIR = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT_DIR / "reports" / "inventory"

INPUT_PATH = REPORT_DIR / "inventory_risk_report.csv"


def main() -> None:

    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT_PATH)

    risk_order = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

    # 1. Inventory risk distribution.
    risk_counts = (
        df["risk_level"]
        .value_counts()
        .reindex(risk_order, fill_value=0)
        .rename_axis("risk_level")
        .reset_index(name="products")
    )

    fig = px.bar(
        risk_counts,
        x="risk_level",
        y="products",
        category_orders={"risk_level": risk_order},
        title="Inventory Risk Distribution",
        labels={
            "risk_level": "Risk Level",
            "products": "Number of Products",
        },
        text="products",
    )

    fig.update_layout(showlegend=False)

    fig.write_html(
        REPORT_DIR / "risk_distribution.html"
    )

    # 2. Stock coverage versus supplier lead time.
    coverage = df.dropna(
        subset=["stock_coverage_days"]
    ).copy()

    comparison = coverage.melt(
        id_vars=["product_name"],
        value_vars=[
            "stock_coverage_days",
            "lead_time_days",
        ],
        var_name="metric",
        value_name="days",
    )

    comparison["metric"] = comparison["metric"].map({
        "stock_coverage_days": "Stock Coverage",
        "lead_time_days": "Supplier Lead Time",
    })

    fig = px.bar(
        comparison,
        x="product_name",
        y="days",
        color="metric",
        barmode="group",
        title="Stock Coverage vs Supplier Lead Time",
        labels={
            "product_name": "Product",
            "days": "Days",
            "metric": "Metric",
        },
    )

    fig.update_layout(
        xaxis_tickangle=-45,
    )

    fig.write_html(
        REPORT_DIR / "stock_coverage_vs_lead_time.html"
    )

    # 3. Estimated stockout timeline.
    stockout = df.dropna(
        subset=["estimated_stockout_date"]
    ).copy()

    if not stockout.empty:

        stockout["estimated_stockout_date"] = pd.to_datetime(
            stockout["estimated_stockout_date"]
        )

        stockout = stockout.sort_values(
            "estimated_stockout_date",
            ascending=False,
        )

        fig = px.scatter(
            stockout,
            x="estimated_stockout_date",
            y="product_name",
            color="risk_level",
            hover_data=[
                "current_stock",
                "lead_time_days",
                "days_until_stockout",
                "suggested_reorder_quantity",
            ],
            category_orders={
                "risk_level": risk_order,
            },
            title="Estimated Product Stockout Timeline",
            labels={
                "estimated_stockout_date": "Estimated Stockout Date",
                "product_name": "Product",
                "risk_level": "Risk Level",
            },
        )

        fig.update_layout(
            xaxis_title="Estimated Date",
            yaxis_title="Product",
        )

        fig.write_html(
            REPORT_DIR / "estimated_stockout_timeline.html"
        )

    print("Inventory visualizations generated successfully.")
    print(f"Output directory: {REPORT_DIR}")


if __name__ == "__main__":
    main()
