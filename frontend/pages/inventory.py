import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.components.charts import render_inventory_risks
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


@st.cache_data(ttl=60)
def load_inventory_dashboard():
    summary = api_get("/api/v1/inventory/summary")
    risk_payload = api_get(
        "/api/v1/inventory/risks?limit=200&offset=0"
    )

    return summary, extract_items(risk_payload)


@st.cache_data(ttl=60)
def load_product_history(product_id):
    payload = api_get(
        f"/api/v1/inventory/{product_id}?limit=100&offset=0"
    )
    return extract_items(payload)


def format_number(value, decimals=0):
    if value is None:
        return "—"

    try:
        return f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return "—"


st.title("📦 Inventory Dashboard")
st.caption("Stock monitoring, inventory risk analysis and reorder planning")

try:
    summary, risk_items = load_inventory_dashboard()
except APIError as exc:
    st.error(f"Could not load inventory data: {exc}")
    st.stop()

if not isinstance(summary, dict):
    st.error("The inventory summary API returned an unexpected response.")
    st.stop()

# Current stock overview
st.subheader("Current Stock Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Products Tracked",
    format_number(summary.get("products_tracked")),
)
col2.metric(
    "Inventory Records",
    format_number(summary.get("snapshot_records")),
)
col3.metric(
    "At/Below Reorder Level",
    format_number(summary.get("products_at_or_below_reorder_level")),
)
col4.metric(
    "Out of Stock",
    format_number(summary.get("products_out_of_stock")),
)

latest_snapshot = summary.get("latest_snapshot_date")
st.caption(f"Latest inventory snapshot: {latest_snapshot or 'Not available'}")

st.divider()

# Risk distribution
st.subheader("Inventory Risk Distribution")

if risk_items:
    render_inventory_risks(risk_items)
else:
    st.info("No inventory risk records available.")

st.divider()

risk_df = pd.DataFrame(risk_items)

if not risk_df.empty:
    # Critical and high-risk products
    st.subheader("Critical & High Risk Products")

    critical_high = risk_df[
        risk_df["risk_level"].isin(["CRITICAL", "HIGH"])
    ].copy()

    if critical_high.empty:
        st.success("No critical or high-risk products detected.")
    else:
        display_columns = [
            "product_name",
            "category",
            "current_stock",
            "predicted_daily_demand",
            "stock_coverage_days",
            "estimated_stockout_date",
            "risk_level",
        ]

        available_columns = [
            col for col in display_columns if col in critical_high.columns
        ]

        critical_high = critical_high.sort_values(
            by="days_until_stockout",
            ascending=True,
            na_position="last",
        )

        st.dataframe(
            critical_high[available_columns],
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # Estimated stockout timeline
    st.subheader("Estimated Stockout Timeline")

    if "estimated_stockout_date" in risk_df.columns:
        timeline = risk_df.dropna(
            subset=["estimated_stockout_date"]
        ).copy()

        if not timeline.empty:
            timeline["estimated_stockout_date"] = pd.to_datetime(
                timeline["estimated_stockout_date"],
                errors="coerce",
            )
            timeline = timeline.dropna(
                subset=["estimated_stockout_date"]
            ).sort_values("estimated_stockout_date")

            fig = px.scatter(
                timeline,
                x="estimated_stockout_date",
                y="product_name",
                color="risk_level",
                hover_data=[
                    col for col in [
                        "current_stock",
                        "predicted_daily_demand",
                        "days_until_stockout",
                    ]
                    if col in timeline.columns
                ],
                title="Predicted Stockout Dates by Product",
                labels={
                    "estimated_stockout_date": "Estimated Stockout Date",
                    "product_name": "Product",
                    "risk_level": "Risk Level",
                },
            )
            fig.update_layout(template="plotly_white")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No estimated stockout dates are available.")
    else:
        st.info("Stockout date information is unavailable.")

    st.divider()

    # Suggested reorder quantity
    st.subheader("Suggested Reorder Quantity")

    if "suggested_reorder_quantity" in risk_df.columns:
        reorder_df = risk_df.copy()
        reorder_df["suggested_reorder_quantity"] = pd.to_numeric(
            reorder_df["suggested_reorder_quantity"],
            errors="coerce",
        ).fillna(0)

        reorder_df = reorder_df[
            reorder_df["suggested_reorder_quantity"] > 0
        ].sort_values(
            "suggested_reorder_quantity",
            ascending=False,
        )

        reorder_columns = [
            "product_name",
            "category",
            "current_stock",
            "reorder_point",
            "target_stock",
            "suggested_reorder_quantity",
            "risk_level",
        ]

        available_columns = [
            col for col in reorder_columns if col in reorder_df.columns
        ]

        if reorder_df.empty:
            st.info("No reorder recommendations are currently available.")
        else:
            st.dataframe(
                reorder_df[available_columns],
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("Reorder quantity information is unavailable.")

    st.divider()

    # Product-wise inventory history
    st.subheader("Product-wise Stock History")

    if "product_id" in risk_df.columns:
        products = (
            risk_df[["product_id", "product_name"]]
            .drop_duplicates()
            .sort_values("product_name")
        )

        product_names = dict(
            zip(products["product_id"], products["product_name"])
        )

        selected_product = st.selectbox(
            "Select a product",
            options=products["product_id"].tolist(),
            format_func=lambda product_id: (
                f"{product_names.get(product_id, product_id)} "
                f"({product_id})"
            ),
        )

        try:
            history_items = load_product_history(selected_product)
        except APIError as exc:
            st.error(f"Could not load product history: {exc}")
            history_items = []

        history_df = pd.DataFrame(history_items)

        if not history_df.empty and "snapshot_date" in history_df.columns:
            history_df["snapshot_date"] = pd.to_datetime(
                history_df["snapshot_date"],
                errors="coerce",
            )
            history_df = history_df.dropna(
                subset=["snapshot_date"]
            ).sort_values("snapshot_date")

            if not history_df.empty and "stock_on_hand" in history_df.columns:
                fig = px.line(
                    history_df,
                    x="snapshot_date",
                    y="stock_on_hand",
                    markers=True,
                    title=f"Stock History — {product_names.get(selected_product)}",
                    labels={
                        "snapshot_date": "Snapshot Date",
                        "stock_on_hand": "Stock on Hand",
                    },
                )

                if "reorder_level" in history_df.columns:
                    fig.add_scatter(
                        x=history_df["snapshot_date"],
                        y=history_df["reorder_level"],
                        mode="lines",
                        name="Reorder Level",
                        line={"dash": "dash"},
                    )

                fig.update_layout(template="plotly_white")
                st.plotly_chart(fig, use_container_width=True)

                history_columns = [
                    col for col in [
                        "snapshot_date",
                        "stock_on_hand",
                        "reorder_level",
                        "lead_time_days",
                    ]
                    if col in history_df.columns
                ]

                st.dataframe(
                    history_df[history_columns].sort_values(
                        "snapshot_date",
                        ascending=False,
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("Stock history does not contain stock quantity data.")
        else:
            st.info("No stock history available for this product.")
else:
    st.info("Inventory risk analysis did not return any products.")
