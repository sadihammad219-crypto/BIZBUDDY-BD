import streamlit as st

from frontend.lib.api_client import APIError, api_get
from frontend.components.charts import (
    render_sales_trend,
    render_top_products,
    render_category_performance,
    render_inventory_risks,
    render_sentiment_distribution,
)


@st.cache_data(ttl=60)
def load_dashboard_data():
    # Determine offset to fetch the latest 90 available days.
    daily_info = api_get(
        "/api/v1/analytics/sales-trends",
        params={
            "granularity": "daily",
            "limit": 1,
        },
    )

    daily_offset = max(daily_info["total"] - 90, 0)

    return {
        "overview": api_get("/api/v1/analytics/overview"),

        "sales_trends": api_get(
            "/api/v1/analytics/sales-trends",
            params={
                "granularity": "daily",
                "limit": 90,
                "offset": daily_offset,
            },
        ),

        "products": api_get(
            "/api/v1/analytics/products",
            params={
                "limit": 10,
                "order_by": "revenue",
                "sort_order": "desc",
            },
        ),

        "categories": api_get(
            "/api/v1/analytics/categories",
            params={
                "order_by": "revenue",
                "sort_order": "desc",
            },
        ),

        "inventory_summary": api_get(
            "/api/v1/inventory/summary"
        ),

        "inventory_risks": api_get(
            "/api/v1/inventory/risks",
            params={"limit": 200},
        ),

        "feedback": api_get(
            "/api/v1/analytics/feedback"
        ),
    }


def main():
    st.title("Business Overview")
    st.caption(
        "Monitor your retail business performance from one dashboard."
    )

    if st.button("Refresh Dashboard"):
        load_dashboard_data.clear()
        st.rerun()

    try:
        data = load_dashboard_data()

    except APIError as exc:
        st.error(str(exc))
        st.info(
            "Start the FastAPI backend using: "
            "`uv run fastapi dev app/main.py`"
        )
        return

    overview = data["overview"]

    # Main business KPIs.
    st.subheader("Business Performance")

    columns = st.columns(4)

    columns[0].metric(
        "Net Revenue",
        f"৳{overview['net_revenue']:,.2f}",
    )

    columns[1].metric(
        "Gross Profit",
        f"৳{overview['gross_profit']:,.2f}",
    )

    columns[2].metric(
        "Transactions",
        f"{overview['total_transactions']:,}",
    )

    columns[3].metric(
        "Units Sold",
        f"{overview['total_units_sold']:,.0f}",
    )

    columns = st.columns(4)

    columns[0].metric(
        "Gross Revenue",
        f"৳{overview['gross_revenue']:,.2f}",
    )

    columns[1].metric(
        "Gross Margin",
        f"{overview['gross_margin_pct']:.2f}%",
    )

    columns[2].metric(
        "Average Transaction",
        f"৳{overview['average_transaction_value']:,.2f}",
    )

    columns[3].metric(
        "Total Discounts",
        f"৳{overview['total_discounts']:,.2f}",
    )

    st.divider()

    # Sales trend.
    st.subheader("Sales Performance")

    render_sales_trend(
        data["sales_trends"]["items"]
    )

    col1, col2 = st.columns(2)

    with col1:
        render_top_products(
            data["products"]["items"]
        )

    with col2:
        render_category_performance(
            data["categories"]["items"]
        )

    st.divider()

    # Inventory and customer analytics.
    st.subheader("Operational Insights")

    inventory = data["inventory_summary"]

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Products Tracked",
            inventory["products_tracked"],
        )
        st.metric(
            "Products at or Below Reorder Level",
            inventory["products_at_or_below_reorder_level"],
        )
        st.metric(
            "Products Out of Stock",
            inventory["products_out_of_stock"],
        )

        render_inventory_risks(
            data["inventory_risks"]["items"]
        )

    with col2:
        feedback = data["feedback"]

        st.metric(
            "Customer Feedback",
            f"{feedback['total_feedback']:,}",
        )

        confidence = feedback["average_prediction_confidence"]

        st.metric(
            "Average AI Prediction Confidence",
            (
                f"{confidence:.2%}"
                if confidence is not None
                else "N/A"
            ),
        )

        render_sentiment_distribution(feedback)

    st.caption(
        "Data source: BizBuddy BD FastAPI | "
        "Dashboard data cache: 60 seconds"
    )


if __name__ == "__main__":
    main()