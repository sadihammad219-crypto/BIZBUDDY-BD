import sqlite3
from datetime import date

import pandas as pd

from app.api.routes import (
    agent as agent_route,
    analytics as analytics_route,
    feedback as feedback_route,
    health as health_route,
    inventory as inventory_route,
    products as products_route,
    sales as sales_route,
)


PRODUCT = {
    "product_id": "P_TEST",
    "product_name": "Test Product",
    "category": "Test Category",
    "unit": "pcs",
}

SALE = {
    "sale_id": "S_TEST",
    "transaction_id": "T_TEST",
    "transaction_date": "2026-12-01T10:00:00",
    "product_id": "P_TEST",
    "product_name": "Test Product",
    "quantity": 2.0,
    "unit_price": 100.0,
    "unit_cost": 70.0,
    "discount_amount": 10.0,
    "gross_revenue": 200.0,
    "net_revenue": 190.0,
    "gross_profit": 50.0,
}

INVENTORY_RECORD = {
    "product_id": "P_TEST",
    "product_name": "Test Product",
    "category": "Test Category",
    "unit": "pcs",
    "snapshot_date": "2026-12-08T00:00:00",
    "stock_on_hand": 20.0,
    "reorder_level": 10.0,
    "lead_time_days": 3,
}

INVENTORY_SUMMARY = {
    "products_tracked": 24,
    "snapshot_records": 17520,
    "latest_snapshot_date": "2026-12-08T00:00:00",
    "products_at_or_below_reorder_level": 5,
    "products_out_of_stock": 1,
}

RISK_RECORD = {
    "product_id": "P_TEST",
    "product_name": "Test Product",
    "category": "Test Category",
    "unit": "pcs",
    "snapshot_date": "2026-12-08",
    "current_stock": 5.0,
    "historical_daily_mean": 2.0,
    "historical_daily_std": 0.5,
    "predicted_daily_demand": 2.2,
    "lead_time_days": 3,
    "lead_time_demand": 6.6,
    "safety_stock": 2.0,
    "reorder_point": 8.6,
    "target_stock": 20.0,
    "stock_coverage_days": 2.27,
    "estimated_stockout_date": "2026-12-10",
    "days_until_stockout": 2,
    "suggested_reorder_quantity": 15.0,
    "risk_level": "CRITICAL",
}

FEEDBACK = {
    "feedback_id": "F_TEST",
    "feedback_date": "2026-12-01T12:00:00",
    "product_id": "P_TEST",
    "review_text": "Good product",
    "language": "en",
    "synthetic_reference_label": "positive",
    "predicted_sentiment": "positive",
    "confidence": 0.95,
    "model": "test-model",
}

FEEDBACK_SUMMARY = {
    "total_feedback": 100,
    "language_distribution": {"en": 60, "bn": 40},
    "synthetic_reference_distribution": {
        "positive": 50,
        "neutral": 30,
        "negative": 20,
    },
    "predicted_sentiment_distribution": {
        "positive": 55,
        "neutral": 25,
        "negative": 20,
    },
    "average_prediction_confidence": 0.91,
    "predictions_available": True,
}


# Health API

def test_health_success(client, tmp_path, monkeypatch):
    database_path = tmp_path / "health_test.db"

    connection = sqlite3.connect(database_path)
    try:
        for table in ("products", "sales", "inventory", "feedback"):
            connection.execute(
                f"CREATE TABLE {table} (id INTEGER)"
            )
        connection.commit()
    finally:
        connection.close()

    monkeypatch.setattr(
        health_route,
        "DEFAULT_DATABASE_PATH",
        database_path,
    )

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
    }


def test_health_missing_database(client, tmp_path, monkeypatch):
    monkeypatch.setattr(
        health_route,
        "DEFAULT_DATABASE_PATH",
        tmp_path / "missing.db",
    )

    response = client.get("/health")

    assert response.status_code == 503


# Products API

def test_list_products(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "list_products",
        lambda **kwargs: ([PRODUCT], 1),
    )

    response = client.get(
        "/api/v1/products",
        params={"limit": 10, "offset": 0},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["product_id"] == "P_TEST"


def test_create_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "create_product",
        lambda payload: payload,
    )

    response = client.post(
        "/api/v1/products",
        json={
            **PRODUCT,
            "product_name": "  Test Product  ",
        },
    )

    assert response.status_code == 201
    assert response.json()["product_name"] == "Test Product"


def test_create_product_validation(client):
    response = client.post(
        "/api/v1/products",
        json={
            "product_id": "",
            "product_name": "",
            "category": "Test",
            "unit": "pcs",
        },
    )

    assert response.status_code == 422


def test_create_product_conflict(client, monkeypatch):
    def raise_conflict(payload):
        raise sqlite3.IntegrityError("duplicate")

    monkeypatch.setattr(
        products_route.retail_queries,
        "create_product",
        raise_conflict,
    )

    response = client.post(
        "/api/v1/products",
        json=PRODUCT,
    )

    assert response.status_code == 409


def test_get_missing_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "get_product",
        lambda product_id: None,
    )

    response = client.get("/api/v1/products/UNKNOWN")

    assert response.status_code == 404


def test_update_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "update_product",
        lambda product_id, payload: {
            **PRODUCT,
            **payload,
        },
    )

    response = client.put(
        "/api/v1/products/P_TEST",
        json={
            "product_name": "Updated Product",
            "category": "Updated Category",
            "unit": "pcs",
        },
    )

    assert response.status_code == 200
    assert response.json()["product_name"] == "Updated Product"


def test_delete_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "delete_product",
        lambda product_id: True,
    )

    response = client.delete("/api/v1/products/P_TEST")

    assert response.status_code == 204


# Sales API

def test_sales_summary(client, monkeypatch):
    summary = {
        "sales_records": 10,
        "transactions": 8,
        "units_sold": 20.0,
        "gross_revenue": 2000.0,
        "total_discount": 100.0,
        "net_revenue": 1900.0,
        "cost_of_goods_sold": 1400.0,
        "gross_profit": 500.0,
        "average_transaction_value": 237.5,
    }

    monkeypatch.setattr(
        sales_route.retail_queries,
        "get_sales_summary",
        lambda **kwargs: summary,
    )

    response = client.get("/api/v1/sales/summary")

    assert response.status_code == 200
    assert response.json()["net_revenue"] == 1900.0


def test_list_sales(client, monkeypatch):
    monkeypatch.setattr(
        sales_route.retail_queries,
        "list_sales",
        lambda **kwargs: ([SALE], 1),
    )

    response = client.get(
        "/api/v1/sales",
        params={"limit": 10, "offset": 0},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["sale_id"] == "S_TEST"


def test_sales_invalid_date_range(client):
    response = client.get(
        "/api/v1/sales",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 422


# Inventory API

def test_inventory_summary(client, monkeypatch):
    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "get_inventory_summary",
        lambda: INVENTORY_SUMMARY,
    )

    response = client.get("/api/v1/inventory/summary")

    assert response.status_code == 200
    assert response.json()["products_tracked"] == 24


def test_inventory_risk_filter(client, monkeypatch):
    report = pd.DataFrame([
        RISK_RECORD,
        {**RISK_RECORD, "product_id": "P_OTHER", "risk_level": "LOW"},
    ])

    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "get_inventory_risk_report",
        lambda: report,
    )

    response = client.get(
        "/api/v1/inventory/risks",
        params={"risk_level": "CRITICAL"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["risk_level"] == "CRITICAL"


def test_inventory_invalid_risk_level(client):
    response = client.get(
        "/api/v1/inventory/risks",
        params={"risk_level": "UNKNOWN"},
    )

    assert response.status_code == 422


def test_list_inventory(client, monkeypatch):
    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "list_inventory",
        lambda **kwargs: ([INVENTORY_RECORD], 1),
    )

    response = client.get("/api/v1/inventory")

    assert response.status_code == 200
    assert response.json()["items"][0]["stock_on_hand"] == 20.0


def test_inventory_history_missing_product(client, monkeypatch):
    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "list_inventory",
        lambda **kwargs: ([], 0),
    )
    monkeypatch.setattr(
        inventory_route.retail_queries,
        "get_product",
        lambda product_id: None,
    )

    response = client.get("/api/v1/inventory/UNKNOWN")

    assert response.status_code == 404


# Customer Feedback API

def test_feedback_summary(client, monkeypatch):
    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "get_feedback_summary",
        lambda **kwargs: FEEDBACK_SUMMARY,
    )

    response = client.get("/api/v1/feedback/summary")

    assert response.status_code == 200
    assert response.json()["total_feedback"] == 100


def test_list_feedback(client, monkeypatch):
    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "list_feedback",
        lambda **kwargs: ([FEEDBACK], 1),
    )

    response = client.get(
        "/api/v1/feedback",
        params={"sentiment": "positive"},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["predicted_sentiment"] == "positive"


def test_feedback_invalid_date_range(client):
    response = client.get(
        "/api/v1/feedback",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 422


def test_get_missing_feedback(client, monkeypatch):
    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "get_feedback",
        lambda feedback_id: None,
    )

    response = client.get("/api/v1/feedback/UNKNOWN")

    assert response.status_code == 404


# Business Analytics API

def test_analytics_overview(client, monkeypatch):
    overview = {
        "total_transactions": 10,
        "total_sales_lines": 20,
        "total_units_sold": 30.0,
        "gross_revenue": 3000.0,
        "total_discounts": 100.0,
        "net_revenue": 2900.0,
        "cost_of_goods_sold": 2000.0,
        "gross_profit": 900.0,
        "gross_margin_pct": 31.03,
        "average_transaction_value": 290.0,
    }

    monkeypatch.setattr(
        analytics_route.analytics_queries,
        "get_business_overview",
        lambda: overview,
    )

    response = client.get("/api/v1/analytics/overview")

    assert response.status_code == 200
    assert response.json()["net_revenue"] == 2900.0


def test_analytics_sales_trends(client, monkeypatch):
    item = {
        "period": "2026-12-01",
        "revenue": 1000.0,
        "gross_profit": 300.0,
        "units_sold": 10.0,
        "transactions": 5,
    }

    monkeypatch.setattr(
        analytics_route.analytics_queries,
        "get_sales_trends",
        lambda **kwargs: ([item], 1),
    )

    response = client.get(
        "/api/v1/analytics/sales-trends",
        params={"granularity": "daily"},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["revenue"] == 1000.0


def test_analytics_products(client, monkeypatch):
    item = {
        **PRODUCT,
        "total_quantity": 10.0,
        "revenue": 1000.0,
        "gross_profit": 300.0,
        "transactions": 5,
        "gross_margin_pct": 30.0,
    }

    monkeypatch.setattr(
        analytics_route.analytics_queries,
        "get_product_performance",
        lambda **kwargs: ([item], 1),
    )

    response = client.get("/api/v1/analytics/products")

    assert response.status_code == 200
    assert response.json()["items"][0]["product_id"] == "P_TEST"


def test_analytics_categories(client, monkeypatch):
    item = {
        "category": "Test Category",
        "products": 2,
        "quantity_sold": 20.0,
        "revenue": 2000.0,
        "gross_profit": 500.0,
    }

    monkeypatch.setattr(
        analytics_route.analytics_queries,
        "get_category_performance",
        lambda **kwargs: ([item], 1),
    )

    response = client.get("/api/v1/analytics/categories")

    assert response.status_code == 200
    assert response.json()["items"][0]["category"] == "Test Category"


def test_analytics_invalid_granularity(client):
    response = client.get(
        "/api/v1/analytics/sales-trends",
        params={"granularity": "yearly"},
    )

    assert response.status_code == 422


# AI Agent API

def test_agent_chat_success(client, monkeypatch):
    monkeypatch.setattr(
        agent_route,
        "ask_business_question",
        lambda question, thread_id: "Your net revenue is ৳1,900.",
    )

    response = client.post(
        "/api/v1/agent/chat",
        json={
            "question": "What is my net revenue?",
            "thread_id": "test-thread-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["thread_id"] == "test-thread-001"
    assert "net revenue" in response.json()["answer"]


def test_agent_generates_thread_id(client, monkeypatch):
    monkeypatch.setattr(
        agent_route,
        "ask_business_question",
        lambda question, thread_id: "Test response",
    )

    response = client.post(
        "/api/v1/agent/chat",
        json={"question": "Hello"},
    )

    assert response.status_code == 200
    assert response.json()["thread_id"]


def test_agent_validation_error(client, monkeypatch):
    monkeypatch.setattr(
        agent_route,
        "ask_business_question",
        lambda question, thread_id: (_ for _ in ()).throw(
            ValueError("Invalid question")
        ),
    )

    response = client.post(
        "/api/v1/agent/chat",
        json={"question": "Test"},
    )

    assert response.status_code == 422


def test_agent_upstream_error(client, monkeypatch):
    monkeypatch.setattr(
        agent_route,
        "ask_business_question",
        lambda question, thread_id: (_ for _ in ()).throw(
            RuntimeError("Mocked provider failure")
        ),
    )

    response = client.post(
        "/api/v1/agent/chat",
        json={"question": "Test"},
    )

    assert response.status_code == 502


def test_agent_rejects_empty_question(client):
    response = client.post(
        "/api/v1/agent/chat",
        json={"question": "   "},
    )

    assert response.status_code == 422
