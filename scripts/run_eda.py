
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px

from app.services.data_ingestion import load_retail_dataset


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "sample"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORT_DIR = ROOT_DIR / "reports" / "eda"


def prepare_sales_data(sales: pd.DataFrame) -> pd.DataFrame:
    """Calculate financial metrics for each sales line."""

    sales = sales.copy()

    sales["gross_revenue"] = (
        sales["quantity"] * sales["unit_price"]
    )

    sales["net_revenue"] = (
        sales["gross_revenue"] - sales["discount_amount"]
    )

    sales["cost_of_goods_sold"] = (
        sales["quantity"] * sales["unit_cost"]
    )

    sales["gross_profit"] = (
        sales["net_revenue"] - sales["cost_of_goods_sold"]
    )

    sales["sale_date"] = sales["transaction_date"].dt.normalize()

    sales["month"] = (
        sales["transaction_date"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    return sales


def calculate_sales_metrics(
    sales: pd.DataFrame,
) -> dict[str, float]:

    return {
        "total_transactions": int(
            sales["transaction_id"].nunique()
        ),
        "total_sales_lines": len(sales),
        "total_units_sold": float(sales["quantity"].sum()),
        "gross_revenue": float(sales["gross_revenue"].sum()),
        "total_discounts": float(sales["discount_amount"].sum()),
        "net_revenue": float(sales["net_revenue"].sum()),
        "cost_of_goods_sold": float(
            sales["cost_of_goods_sold"].sum()
        ),
        "gross_profit": float(sales["gross_profit"].sum()),
    }


def analyze_daily_sales(
    sales: pd.DataFrame,
) -> pd.DataFrame:

    return (
        sales.groupby("sale_date", as_index=False)
        .agg(
            revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            units_sold=("quantity", "sum"),
            transactions=("transaction_id", "nunique"),
        )
    )


def analyze_monthly_sales(
    sales: pd.DataFrame,
) -> pd.DataFrame:

    return (
        sales.groupby("month", as_index=False)
        .agg(
            revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            units_sold=("quantity", "sum"),
            transactions=("transaction_id", "nunique"),
        )
    )


def analyze_products(
    sales: pd.DataFrame,
    products: pd.DataFrame,
) -> pd.DataFrame:

    performance = (
        sales.groupby("product_id", as_index=False)
        .agg(
            total_quantity=("quantity", "sum"),
            revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            transactions=("transaction_id", "nunique"),
        )
    )

    performance = performance.merge(
        products,
        on="product_id",
        how="left",
        validate="one_to_one",
    )

    performance["gross_margin_pct"] = (
        performance["gross_profit"]
        / performance["revenue"].replace(0, pd.NA)
        * 100
    )

    return performance.sort_values(
        "revenue",
        ascending=False,
    )


def analyze_categories(
    product_performance: pd.DataFrame,
) -> pd.DataFrame:

    return (
        product_performance.groupby(
            "category",
            as_index=False,
        )
        .agg(
            products=("product_id", "nunique"),
            quantity_sold=("total_quantity", "sum"),
            revenue=("revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .sort_values("revenue", ascending=False)
    )


def analyze_inventory(
    inventory: pd.DataFrame,
    products: pd.DataFrame,
) -> pd.DataFrame:

    stock = inventory.copy()

    stock["below_reorder_level"] = (
        stock["stock_on_hand"] <= stock["reorder_level"]
    )

    stock["stockout"] = stock["stock_on_hand"] == 0

    summary = (
        stock.groupby("product_id", as_index=False)
        .agg(
            average_stock=("stock_on_hand", "mean"),
            minimum_stock=("stock_on_hand", "min"),
            low_stock_days=("below_reorder_level", "sum"),
            stockout_days=("stockout", "sum"),
            snapshot_days=("snapshot_date", "count"),
        )
    )

    summary["low_stock_rate_pct"] = (
        summary["low_stock_days"]
        / summary["snapshot_days"]
        * 100
    )

    return summary.merge(
        products,
        on="product_id",
        how="left",
        validate="one_to_one",
    ).sort_values(
        "stockout_days",
        ascending=False,
    )


def analyze_feedback(
    feedback: pd.DataFrame,
) -> pd.DataFrame:

    return (
        feedback.groupby(
            ["language", "sentiment_label"],
            dropna=False,
            as_index=False,
        )
        .size()
        .rename(columns={"size": "feedback_count"})
    )


def generate_charts(
    daily: pd.DataFrame,
    monthly: pd.DataFrame,
    products: pd.DataFrame,
    inventory: pd.DataFrame,
) -> None:

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Daily revenue trend.
    fig = px.line(
        daily,
        x="sale_date",
        y="revenue",
        title="Daily Net Revenue Trend",
        labels={
            "sale_date": "Date",
            "revenue": "Net Revenue (BDT)",
        },
    )

    fig.write_html(REPORT_DIR / "daily_revenue.html")

    # 2. Monthly revenue trend.
    fig = px.line(
        monthly,
        x="month",
        y="revenue",
        markers=True,
        title="Monthly Net Revenue Trend",
        labels={
            "month": "Month",
            "revenue": "Net Revenue (BDT)",
        },
    )

    fig.write_html(REPORT_DIR / "monthly_revenue.html")

    # 3. Top 10 products by revenue.
    top_products = products.head(10).sort_values("revenue")

    fig = px.bar(
        top_products,
        x="revenue",
        y="product_name",
        orientation="h",
        title="Top 10 Products by Net Revenue",
        labels={
            "revenue": "Net Revenue (BDT)",
            "product_name": "Product",
        },
    )

    fig.write_html(REPORT_DIR / "top_products.html")

    # 4. Inventory stockout risk.
    top_risks = inventory.head(10).sort_values(
        "stockout_days"
    )

    fig = px.bar(
        top_risks,
        x="stockout_days",
        y="product_name",
        orientation="h",
        title="Products with Highest Stockout Days",
        labels={
            "stockout_days": "Stockout Days",
            "product_name": "Product",
        },
    )

    fig.write_html(REPORT_DIR / "inventory_risk.html")


def main() -> None:

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading retail datasets...")

    dataset = load_retail_dataset(DATA_DIR)

    # Prepare sales records.
    sales = prepare_sales_data(dataset.sales)

    print("Calculating sales metrics...")

    metrics = calculate_sales_metrics(sales)

    daily = analyze_daily_sales(sales)
    monthly = analyze_monthly_sales(sales)

    products = analyze_products(
        sales,
        dataset.products,
    )

    categories = analyze_categories(products)

    inventory = analyze_inventory(
        dataset.inventory,
        dataset.products,
    )

    feedback = analyze_feedback(dataset.feedback)

    # Save processed analytical results.
    daily.to_csv(
        PROCESSED_DIR / "daily_sales.csv",
        index=False,
    )

    monthly.to_csv(
        PROCESSED_DIR / "monthly_sales.csv",
        index=False,
    )

    products.to_csv(
        PROCESSED_DIR / "product_performance.csv",
        index=False,
    )

    categories.to_csv(
        PROCESSED_DIR / "category_performance.csv",
        index=False,
    )

    inventory.to_csv(
        PROCESSED_DIR / "inventory_risk_summary.csv",
        index=False,
    )

    feedback.to_csv(
        PROCESSED_DIR / "feedback_sentiment_summary.csv",
        index=False,
    )

    pd.DataFrame(
        metrics.items(),
        columns=["metric", "value"],
    ).to_csv(
        PROCESSED_DIR / "business_metrics.csv",
        index=False,
    )

    # Generate interactive charts.
    generate_charts(
        daily,
        monthly,
        products,
        inventory,
    )

    # Display important business findings.
    print("\nBIZBUDDY BD — EDA SUMMARY")
    print("=" * 45)

    for metric, value in metrics.items():
        print(f"{metric:25}: {value:,.2f}")

    print("\nTOP 5 PRODUCTS BY REVENUE")

    print(
        products[
            ["product_name", "revenue", "gross_profit"]
        ].head(5).to_string(index=False)
    )

    print("\nCATEGORY PERFORMANCE")

    print(
        categories[
            ["category", "revenue", "gross_profit"]
        ].to_string(index=False)
    )

    print("\nTOP 5 INVENTORY RISKS")

    print(
        inventory[
            ["product_name", "stockout_days", "low_stock_days"]
        ].head(5).to_string(index=False)
    )

    print("\nEDA completed successfully.")
    print(f"Processed data: {PROCESSED_DIR}")
    print(f"Interactive charts: {REPORT_DIR}")


if __name__ == "__main__":
    main()
