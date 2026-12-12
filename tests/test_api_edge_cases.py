import sqlite3

import pytest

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
    "total_feedback": 1,
    "language_distribution": {"en": 1},
    "synthetic_reference_distribution": {"positive": 1},
    "predicted_sentiment_distribution": {
        "positive": 1,
        "neutral": 0,
        "negative": 0,
    },
    "average_prediction_confidence": 0.95,
    "predictions_available": True,
}


# Health error handling

def test_health_missing_tables(client, tmp_path, monkeypatch):
    database_path = tmp_path / "incomplete.db"
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("CREATE TABLE products (id INTEGER)")
        connection.commit()
    finally:
        connection.close()

    monkeypatch.setattr(
        health_route,
        "DEFAULT_DATABASE_PATH",
        database_path,
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert "Missing database tables" in response.json()["detail"]


def test_health_sqlite_error(client, monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.OperationalError("database unavailable")

    monkeypatch.setattr(
        health_route.sqlite3,
        "connect",
        fail_connect,
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "SQLite database is unavailable."


# Product edge cases

def test_get_product_success(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "get_product",
        lambda product_id: PRODUCT,
    )

    response = client.get("/api/v1/products/P_TEST")

    assert response.status_code == 200
    assert response.json()["product_id"] == "P_TEST"


def test_update_missing_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "update_product",
        lambda product_id, payload: None,
    )

    response = client.put(
        "/api/v1/products/UNKNOWN",
        json={
            "product_name": "Updated Product",
            "category": "Updated Category",
            "unit": "pcs",
        },
    )

    assert response.status_code == 404


def test_delete_product_conflict(client, monkeypatch):
    def raise_conflict(product_id):
        raise sqlite3.IntegrityError("referenced product")

    monkeypatch.setattr(
        products_route.retail_queries,
        "delete_product",
        raise_conflict,
    )

    response = client.delete("/api/v1/products/P_TEST")

    assert response.status_code == 409


def test_delete_missing_product(client, monkeypatch):
    monkeypatch.setattr(
        products_route.retail_queries,
        "delete_product",
        lambda product_id: False,
    )

    response = client.delete("/api/v1/products/UNKNOWN")

    assert response.status_code == 404


# Sales edge cases

def test_get_sale_success(client, monkeypatch):
    monkeypatch.setattr(
        sales_route.retail_queries,
        "get_sale",
        lambda sale_id: SALE,
    )

    response = client.get("/api/v1/sales/S_TEST")

    assert response.status_code == 200
    assert response.json()["sale_id"] == "S_TEST"


def test_get_missing_sale(client, monkeypatch):
    monkeypatch.setattr(
        sales_route.retail_queries,
        "get_sale",
        lambda sale_id: None,
    )

    response = client.get("/api/v1/sales/UNKNOWN")

    assert response.status_code == 404


# Inventory edge cases

def test_inventory_invalid_date_range(client):
    response = client.get(
        "/api/v1/inventory",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 422


def test_inventory_risk_service_error(client, monkeypatch):
    def fail():
        raise ValueError("forecast report unavailable")

    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "get_inventory_risk_report",
        fail,
    )

    response = client.get("/api/v1/inventory/risks")

    assert response.status_code == 503


def test_inventory_history_success(client, monkeypatch):
    monkeypatch.setattr(
        inventory_route.inventory_queries,
        "list_inventory",
        lambda **kwargs: ([INVENTORY_RECORD], 1),
    )

    response = client.get("/api/v1/inventory/P_TEST")

    assert response.status_code == 200
    assert response.json()["items"][0]["product_id"] == "P_TEST"


# Analytics validation and service errors

def test_analytics_invalid_date_range(client):
    response = client.get(
        "/api/v1/analytics/sales-trends",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("path", "service_name", "params"),
    [
        (
            "/api/v1/analytics/overview",
            "get_business_overview",
            None,
        ),
        (
            "/api/v1/analytics/sales-trends",
            "get_sales_trends",
            {"granularity": "daily"},
        ),
        (
            "/api/v1/analytics/products",
            "get_product_performance",
            None,
        ),
        (
            "/api/v1/analytics/categories",
            "get_category_performance",
            None,
        ),
        (
            "/api/v1/analytics/feedback",
            "get_analytics_feedback",
            None,
        ),
    ],
)
def test_analytics_service_error(
    client,
    monkeypatch,
    path,
    service_name,
    params,
):
    def fail(*args, **kwargs):
        raise FileNotFoundError("test report unavailable")

    monkeypatch.setattr(
        analytics_route.analytics_queries,
        service_name,
        fail,
    )

    response = client.get(path, params=params)

    assert response.status_code == 503
    assert "Analytics data unavailable" in response.json()["detail"]


def test_analytics_feedback_success(client, monkeypatch):
    monkeypatch.setattr(
        analytics_route.analytics_queries,
        "get_analytics_feedback",
        lambda **kwargs: FEEDBACK_SUMMARY,
    )

    response = client.get("/api/v1/analytics/feedback")

    assert response.status_code == 200
    assert response.json()["total_feedback"] == 1


# Feedback error and success paths

def test_feedback_invalid_summary_date_range(client):
    response = client.get(
        "/api/v1/feedback/summary",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 422


def test_feedback_summary_service_error(client, monkeypatch):
    def fail(**kwargs):
        raise FileNotFoundError("prediction report missing")

    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "get_feedback_summary",
        fail,
    )

    response = client.get("/api/v1/feedback/summary")

    assert response.status_code == 503


def test_feedback_list_service_error(client, monkeypatch):
    def fail(**kwargs):
        raise ValueError("invalid prediction data")

    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "list_feedback",
        fail,
    )

    response = client.get("/api/v1/feedback")

    assert response.status_code == 503


def test_get_feedback_success(client, monkeypatch):
    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "get_feedback",
        lambda feedback_id: FEEDBACK,
    )

    response = client.get("/api/v1/feedback/F_TEST")

    assert response.status_code == 200
    assert response.json()["feedback_id"] == "F_TEST"


# Agent response validation

def test_agent_rejects_empty_response(client, monkeypatch):
    monkeypatch.setattr(
        agent_route,
        "ask_business_question",
        lambda question, thread_id: "   ",
    )

    response = client.post(
        "/api/v1/agent/chat",
        json={"question": "Give me a business summary"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "AI Agent returned an empty response."


def test_get_feedback_service_error(client, monkeypatch):
    def fail(feedback_id):
        raise FileNotFoundError("feedback database unavailable")

    monkeypatch.setattr(
        feedback_route.feedback_queries,
        "get_feedback",
        fail,
    )

    response = client.get("/api/v1/feedback/F_TEST")

    assert response.status_code == 503
    assert "Feedback service unavailable" in response.json()["detail"]
