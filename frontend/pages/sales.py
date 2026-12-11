from datetime import timedelta

import pandas as pd
import streamlit as st

from frontend.lib.api_client import APIError, api_get
from frontend.components.charts import (
    render_sales_trend,
    render_top_products,
    render_category_performance,
)


@st.cache_data(ttl=300)
def get_sales_date_range():
    latest = api_get(
        "/api/v1/sales",
        params={"limit": 1, "offset": 0},
    )

    if latest["total"] == 0:
        return None

    oldest = api_get(
        "/api/v1/sales",
        params={
            "limit": 1,
            "offset": latest["total"] - 1,
        },
    )

    latest_date = pd.Timestamp(
        latest["items"][0]["transaction_date"]
    ).date()

    oldest_date = pd.Timestamp(
        oldest["items"][0]["transaction_date"]
    ).date()

    return oldest_date, latest_date


@st.cache_data(ttl=60)
def load_sales_dashboard(start_date, end_date, granularity):
    date_params = {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
    }

    summary = api_get(
        "/api/v1/sales/summary",
        params=date_params,
    )

    trends = api_get(
        "/api/v1/analytics/sales-trends",
        params={
            **date_params,
            "granularity": granularity,
            "limit": 500,
        },
    )

    # Product/category performance endpoints contain all-time metrics.
    products = api_get(
        "/api/v1/analytics/products",
        params={
            "limit": 10,
            "order_by": "revenue",
            "sort_order": "desc",
        },
    )

    categories = api_get(
        "/api/v1/analytics/categories",
        params={
            "order_by": "revenue",
            "sort_order": "desc",
        },
    )

    sales = api_get(
        "/api/v1/sales",
        params={
            **date_params,
            "limit": 100,
            "offset": 0,
        },
    )

    return {
        "summary": summary,
        "trends": trends,
        "products": products,
        "categories": categories,
        "sales": sales,
    }


def main():
    st.title("Sales Dashboard")
    st.caption(
        "Explore revenue trends, profitability and sales transactions."
    )

    if st.button("Refresh Sales Data"):
        load_sales_dashboard.clear()
        get_sales_date_range.clear()
        st.rerun()

    try:
        available_dates = get_sales_date_range()

        if available_dates is None:
            st.info("No sales data available.")
            return

        first_date, latest_date = available_dates

        default_start = max(
            first_date,
            latest_date - timedelta(days=29),
        )

        # Sales period filter.
        st.subheader("Sales Filters")

        col1, col2, col3 = st.columns([2, 2, 1])

        with col1:
            selected_range = st.date_input(
                "Date range",
                value=(default_start, latest_date),
                min_value=first_date,
                max_value=latest_date,
            )

        with col2:
            granularity = st.selectbox(
                "Trend granularity",
                options=["daily", "monthly"],
                format_func=lambda x: x.capitalize(),
            )

        with col3:
            st.metric("Available Sales Records", "214,368")

        if not isinstance(selected_range, (tuple, list)) or len(selected_range) != 2:
            st.info("Select both a start date and an end date.")
            return

        start_date, end_date = selected_range

        if start_date > end_date:
            st.error("Start date cannot be later than end date.")
            return

        data = load_sales_dashboard(
            start_date,
            end_date,
            granularity,
        )

    except APIError as exc:
        st.error(str(exc))
        st.info(
            "Make sure the FastAPI backend is running."
        )
        return

    summary = data["summary"]

    st.divider()
    st.subheader("Sales Performance")

    # Primary financial KPIs.
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Net Revenue",
        f"৳{summary['net_revenue']:,.2f}",
    )

    col2.metric(
        "Gross Profit",
        f"৳{summary['gross_profit']:,.2f}",
    )

    col3.metric(
        "Transactions",
        f"{summary['transactions']:,}",
    )

    col4.metric(
        "Units Sold",
        f"{summary['units_sold']:,.0f}",
    )

    # Secondary KPIs.
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Gross Revenue",
        f"৳{summary['gross_revenue']:,.2f}",
    )

    col2.metric(
        "Discounts",
        f"৳{summary['total_discount']:,.2f}",
    )

    col3.metric(
        "Cost of Goods Sold",
        f"৳{summary['cost_of_goods_sold']:,.2f}",
    )

    col4.metric(
        "Average Transaction Value",
        f"৳{summary['average_transaction_value']:,.2f}",
    )

    margin = (
        summary["gross_profit"] / summary["net_revenue"] * 100
        if summary["net_revenue"]
        else 0
    )

    st.caption(
        f"Gross Profit Margin: {margin:.2f}%"
    )

    st.divider()

    # Tabs for detailed sales analysis.
    overview_tab, products_tab, records_tab = st.tabs([
        "Sales Trends",
        "Product & Category Analysis",
        "Sales Records",
    ])

    with overview_tab:
        st.subheader(
            f"{granularity.capitalize()} Revenue and Profit Trends"
        )

        render_sales_trend(data["trends"]["items"])

        st.caption(
            f"Showing {data['trends']['total']:,} trend records "
            f"for {start_date} to {end_date}."
        )

    with products_tab:
        st.subheader("Top 10 Products by Revenue")

        render_top_products(data["products"]["items"])

        st.info(
            "Product and category rankings show all-time performance; "
            "the selected date filter applies to sales KPIs, trends "
            "and transaction records."
        )

        st.subheader("Category-wise Revenue")

        render_category_performance(
            data["categories"]["items"]
        )

        product_df = pd.DataFrame(
            data["products"]["items"]
        )

        if not product_df.empty:
            st.subheader("Product Performance Details")

            st.dataframe(
                product_df[
                    [
                        "product_id",
                        "product_name",
                        "category",
                        "total_quantity",
                        "revenue",
                        "gross_profit",
                        "gross_margin_pct",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

    with records_tab:
        st.subheader("Sales Transaction Records")

        sales_data = data["sales"]

        st.caption(
            f"Showing {len(sales_data['items']):,} of "
            f"{sales_data['total']:,} matching sales records."
        )

        if sales_data["items"]:
            sales_df = pd.DataFrame(sales_data["items"])

            st.dataframe(
                sales_df[
                    [
                        "sale_id",
                        "transaction_id",
                        "transaction_date",
                        "product_id",
                        "product_name",
                        "quantity",
                        "unit_price",
                        "discount_amount",
                        "net_revenue",
                        "gross_profit",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No sales records found for this date range.")

    st.caption(
        "Data source: BizBuddy BD FastAPI | "
        "Financial data is filtered by the selected date range."
    )


if __name__ == "__main__":
    main()
