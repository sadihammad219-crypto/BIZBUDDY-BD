from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest
from pydantic import SecretStr

from app.agent import agent as agent_module
from app.agent import tools as agent_tools


# ---------------- Analytical tool registration ----------------

def test_all_analytical_tools_are_registered():
    expected = {
        "business_overview",
        "sales_summary",
        "sales_trends",
        "product_performance",
        "category_performance",
        "list_products",
        "list_sales",
        "inventory_summary",
        "inventory_risks",
        "feedback_summary",
        "search_customer_feedback",
    }

    assert len(agent_tools.ANALYTICAL_TOOLS) == 11
    assert {tool.name for tool in agent_tools.ANALYTICAL_TOOLS} == expected


# ---------------- Tool to service integration ----------------

def test_business_overview_tool(monkeypatch):
    expected = {"net_revenue": 1000}

    monkeypatch.setattr(
        agent_tools.analytics_queries,
        "get_business_overview",
        lambda: expected,
    )

    assert agent_tools.business_overview.invoke({}) == expected


def test_sales_summary_tool_parses_dates(monkeypatch):
    captured = {}
    expected = {"net_revenue": 500}

    def fake_summary(**kwargs):
        captured.update(kwargs)
        return expected

    monkeypatch.setattr(
        agent_tools.retail_queries,
        "get_sales_summary",
        fake_summary,
    )

    result = agent_tools.sales_summary.invoke({
        "product_id": "P001",
        "start_date": "2026-12-01",
        "end_date": "2026-12-10",
    })

    assert result == expected
    assert captured == {
        "product_id": "P001",
        "start_date": date(2026, 12, 1),
        "end_date": date(2026, 12, 10),
    }


def test_sales_trends_tool(monkeypatch):
    captured = {}
    expected_items = [{"date": "2026-12-01", "revenue": 100}]

    def fake_trends(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.analytics_queries,
        "get_sales_trends",
        fake_trends,
    )

    result = agent_tools.sales_trends.invoke({
        "granularity": "daily",
        "start_date": "2026-12-01",
        "end_date": "2026-12-10",
        "limit": 5,
    })

    assert result == {
        "granularity": "daily",
        "items": expected_items,
        "total": 1,
    }
    assert captured == {
        "granularity": "daily",
        "start_date": date(2026, 12, 1),
        "end_date": date(2026, 12, 10),
        "limit": 5,
        "offset": 0,
    }


def test_product_performance_tool(monkeypatch):
    captured = {}
    expected_items = [{"product_id": "P001", "revenue": 500}]

    def fake_performance(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.analytics_queries,
        "get_product_performance",
        fake_performance,
    )

    result = agent_tools.product_performance.invoke({
        "category": "Food",
        "order_by": "gross_profit",
        "limit": 5,
    })

    assert result == {"items": expected_items, "total": 1}
    assert captured == {
        "category": "Food",
        "order_by": "gross_profit",
        "sort_order": "desc",
        "limit": 5,
        "offset": 0,
    }


def test_category_performance_tool(monkeypatch):
    captured = {}
    expected_items = [{"category": "Food", "revenue": 1000}]

    def fake_performance(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.analytics_queries,
        "get_category_performance",
        fake_performance,
    )

    result = agent_tools.category_performance.invoke({
        "order_by": "products",
        "limit": 3,
    })

    assert result == {"items": expected_items, "total": 1}
    assert captured == {
        "order_by": "products",
        "sort_order": "desc",
        "limit": 3,
        "offset": 0,
    }


def test_list_products_tool(monkeypatch):
    captured = {}
    expected_items = [{"product_id": "P001", "product_name": "Rice"}]

    def fake_list(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.retail_queries,
        "list_products",
        fake_list,
    )

    result = agent_tools.list_products.invoke({"limit": 5})

    assert result == {"items": expected_items, "total": 1}
    assert captured == {"limit": 5, "offset": 0}


def test_list_sales_tool(monkeypatch):
    captured = {}
    expected_items = [{"product_id": "P001", "quantity_sold": 2}]

    def fake_list(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.retail_queries,
        "list_sales",
        fake_list,
    )

    result = agent_tools.list_sales.invoke({
        "product_id": "P001",
        "start_date": "2026-12-01",
        "end_date": "2026-12-05",
        "limit": 10,
    })

    assert result == {"items": expected_items, "total": 1}
    assert captured == {
        "limit": 10,
        "offset": 0,
        "product_id": "P001",
        "start_date": date(2026, 12, 1),
        "end_date": date(2026, 12, 5),
    }


def test_inventory_summary_tool(monkeypatch):
    expected = {"products_tracked": 24, "products_out_of_stock": 0}

    monkeypatch.setattr(
        agent_tools.inventory_queries,
        "get_inventory_summary",
        lambda: expected,
    )

    assert agent_tools.inventory_summary.invoke({}) == expected


def test_inventory_risks_tool_filters_and_normalizes_values(monkeypatch):
    report = pd.DataFrame([
        {
            "product_id": "P001",
            "risk_level": "CRITICAL",
            "current_stock": 0,
            "estimated_stockout_date": pd.NaT,
        },
        {
            "product_id": "P002",
            "risk_level": "LOW",
            "current_stock": 20,
            "estimated_stockout_date": "2026-12-20",
        },
    ])

    monkeypatch.setattr(
        agent_tools.inventory_queries,
        "get_inventory_risk_report",
        lambda: report,
    )

    result = agent_tools.inventory_risks.invoke({
        "risk_level": "CRITICAL",
        "limit": 5,
    })

    assert result["total"] == 1
    assert len(result["items"]) == 1
    assert result["items"][0]["product_id"] == "P001"
    assert result["items"][0]["estimated_stockout_date"] is None


def test_feedback_summary_tool(monkeypatch):
    captured = {}
    expected = {"total_feedback": 100}

    def fake_summary(**kwargs):
        captured.update(kwargs)
        return expected

    monkeypatch.setattr(
        agent_tools.feedback_queries,
        "get_feedback_summary",
        fake_summary,
    )

    result = agent_tools.feedback_summary.invoke({
        "product_id": "P001",
        "language": "bn",
    })

    assert result == expected
    assert captured == {"product_id": "P001", "language": "bn"}


def test_search_customer_feedback_tool(monkeypatch):
    captured = {}
    expected_items = [{"feedback_id": 1, "predicted_sentiment": "positive"}]

    def fake_list(**kwargs):
        captured.update(kwargs)
        return expected_items, 1

    monkeypatch.setattr(
        agent_tools.feedback_queries,
        "list_feedback",
        fake_list,
    )

    result = agent_tools.search_customer_feedback.invoke({
        "product_id": "P001",
        "language": "bn",
        "sentiment": "positive",
        "limit": 5,
    })

    assert result == {"items": expected_items, "total": 1}
    assert captured == {
        "limit": 5,
        "offset": 0,
        "product_id": "P001",
        "language": "bn",
        "sentiment": "positive",
    }


# ---------------- Tool input validation ----------------

def test_date_parser_and_validator():
    assert agent_tools._parse_date("2026-12-12") == date(2026, 12, 12)
    assert agent_tools._parse_date(None) is None

    assert agent_tools._validate_dates(
        "2026-12-01",
        "2026-12-12",
    ) == (date(2026, 12, 1), date(2026, 12, 12))


def test_date_parser_rejects_invalid_date():
    with pytest.raises(ValueError):
        agent_tools._parse_date("not-a-date")


def test_date_validator_rejects_start_after_end():
    with pytest.raises(ValueError, match="start_date cannot be later"):
        agent_tools._validate_dates(
            "2026-12-12",
            "2026-12-01",
        )


@pytest.mark.parametrize("limit", [1, 100])
def test_limit_validator_accepts_boundary_values(limit):
    agent_tools._validate_limit(limit)


@pytest.mark.parametrize("limit", [0, -1, 101])
def test_limit_validator_rejects_invalid_values(limit):
    with pytest.raises(ValueError, match="Limit must be between"):
        agent_tools._validate_limit(limit)


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        (agent_tools.sales_trends, {"limit": 101}),
        (agent_tools.product_performance, {"limit": 101}),
        (agent_tools.category_performance, {"limit": 101}),
        (agent_tools.list_products, {"limit": 101}),
        (agent_tools.list_sales, {"limit": 101}),
        (agent_tools.inventory_risks, {"limit": 101}),
        (agent_tools.search_customer_feedback, {"limit": 101}),
    ],
)
def test_analytical_tools_reject_limit_above_100(tool, arguments):
    with pytest.raises(ValueError, match="Limit must be between"):
        tool.invoke(arguments)


def test_sales_summary_rejects_invalid_date_range():
    with pytest.raises(ValueError, match="start_date cannot be later"):
        agent_tools.sales_summary.invoke({
            "start_date": "2026-12-12",
            "end_date": "2026-12-01",
        })


# ---------------- Agent initialization ----------------

def test_agent_factory_uses_groq_and_persistent_checkpointer(monkeypatch):
    agent_module.get_bizbuddy_agent.cache_clear()

    calls = {}
    fake_llm = object()
    fake_checkpointer = object()
    fake_agent = object()

    settings = SimpleNamespace(
        groq_model="openai/gpt-oss-120b",
        groq_api_key=SecretStr("test-groq-key"),
    )

    def fake_chatgroq(**kwargs):
        calls["llm"] = kwargs
        return fake_llm

    def fake_create_agent(**kwargs):
        calls["agent"] = kwargs
        return fake_agent

    monkeypatch.setattr(agent_module, "get_settings", lambda: settings)
    monkeypatch.setattr(agent_module, "ChatGroq", fake_chatgroq)
    monkeypatch.setattr(agent_module, "create_agent", fake_create_agent)
    monkeypatch.setattr(
        agent_module,
        "get_checkpointer",
        lambda: fake_checkpointer,
    )

    try:
        first = agent_module.get_bizbuddy_agent()
        second = agent_module.get_bizbuddy_agent()

        assert first is fake_agent
        assert second is fake_agent

        assert calls["llm"] == {
            "model": "openai/gpt-oss-120b",
            "api_key": "test-groq-key",
            "temperature": 0,
        }

        assert calls["agent"]["model"] is fake_llm
        assert calls["agent"]["tools"] is agent_tools.ANALYTICAL_TOOLS
        assert calls["agent"]["checkpointer"] is fake_checkpointer
        assert calls["agent"]["system_prompt"] == agent_module.SYSTEM_PROMPT
        assert "Do not reveal API keys" in agent_module.SYSTEM_PROMPT
    finally:
        agent_module.get_bizbuddy_agent.cache_clear()


# ---------------- Agent invocation ----------------

def test_run_agent_strips_question_and_thread_id(monkeypatch):
    calls = {}
    expected = {"messages": []}

    class FakeAgent:
        def invoke(self, payload, config):
            calls["payload"] = payload
            calls["config"] = config
            return expected

    monkeypatch.setattr(
        agent_module,
        "get_bizbuddy_agent",
        lambda: FakeAgent(),
    )

    result = agent_module.run_agent(
        "  What are my sales?  ",
        "  test-thread-001  ",
    )

    assert result is expected
    assert calls["payload"] == {
        "messages": [
            {
                "role": "user",
                "content": "What are my sales?",
            }
        ]
    }
    assert calls["config"] == {
        "configurable": {"thread_id": "test-thread-001"}
    }


@pytest.mark.parametrize("question", ["", "   ", None, 123])
def test_run_agent_rejects_invalid_question(question):
    with pytest.raises(ValueError, match="Question cannot be empty"):
        agent_module.run_agent(question, "test-thread")


@pytest.mark.parametrize("thread_id", ["", "   ", None, 123])
def test_run_agent_rejects_invalid_thread_id(thread_id):
    with pytest.raises(ValueError, match="valid thread_id"):
        agent_module.run_agent("Hello", thread_id)


def test_run_agent_rejects_thread_id_longer_than_128_characters():
    with pytest.raises(ValueError, match="cannot exceed 128"):
        agent_module.run_agent("Hello", "x" * 129)


# ---------------- Agent response formatting ----------------

def test_ask_business_question_returns_string_content(monkeypatch):
    monkeypatch.setattr(
        agent_module,
        "run_agent",
        lambda question, thread_id: {
            "messages": [SimpleNamespace(content="Sales are increasing.")]
        },
    )

    result = agent_module.ask_business_question("Sales?", "thread-001")

    assert result == "Sales are increasing."


def test_ask_business_question_joins_text_blocks(monkeypatch):
    content = [
        {"text": "Revenue increased."},
        {"image": "ignored"},
        {"text": "Profit remained stable."},
        "ignored",
        {"other": "ignored"},
    ]

    monkeypatch.setattr(
        agent_module,
        "run_agent",
        lambda question, thread_id: {
            "messages": [SimpleNamespace(content=content)]
        },
    )

    result = agent_module.ask_business_question("Summary?", "thread-001")

    assert result == "Revenue increased.\nProfit remained stable."


def test_ask_business_question_stringifies_other_content(monkeypatch):
    monkeypatch.setattr(
        agent_module,
        "run_agent",
        lambda question, thread_id: {
            "messages": [SimpleNamespace(content=123)]
        },
    )

    result = agent_module.ask_business_question("Question?", "thread-001")

    assert result == "123"
