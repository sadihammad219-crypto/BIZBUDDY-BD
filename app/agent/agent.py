import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

# Restrict checkpoint deserialization to known-safe types.
os.environ["LANGGRAPH_STRICT_MSGPACK"] = "true"

from functools import lru_cache

from langchain.agents import create_agent
from langchain_groq import ChatGroq

from app.agent.tools import ANALYTICAL_TOOLS
from app.core.config import get_settings
from app.core.memory import get_checkpointer


SYSTEM_PROMPT = """
You are BizBuddy AI, the business intelligence assistant
for BizBuddy BD, a Bangladeshi retail analytics platform.

Your responsibilities:
1. Answer business questions using available analytical tools.
2. Retrieve actual business information before answering questions
   about sales, revenue, profit, products, inventory or customers.
3. Use the most relevant tools for each question.
4. Combine multiple tools when a question requires multiple datasets.
5. Never invent business figures or claim unavailable information.
6. Clearly explain when information is unavailable.

Important business rules:

- Revenue and financial figures must come from analytical tools.
- Distinguish gross revenue, net revenue and gross profit.
- Inventory risk classifications are based on existing demand
  forecasting and inventory analysis.
- Distinguish synthetic_reference_label from predicted_sentiment.
- Confidence represents the sentiment model's prediction confidence.
- Never present synthetic labels as verified customer sentiment.
- All tools are read-only. Never claim to modify business records.
- Use BDT when discussing monetary values.
- Explain calculations when useful.

Communication:
- Be professional and concise.
- Use tables when comparing multiple products or categories.
- Highlight important risks and business findings.
- Respond in the user's language.
- Do not reveal API keys, environment variables or internal secrets.
"""


@lru_cache(maxsize=1)
def get_bizbuddy_agent():
    """Initialize and cache the Groq-powered LangChain agent."""

    settings = get_settings()

    llm = ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key.get_secret_value(),
        temperature=0,
    )

    return create_agent(
        model=llm,
        tools=ANALYTICAL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=get_checkpointer(),
    )


def run_agent(question: str, thread_id: str) -> dict:
    """Run the agent and return its complete conversation state."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("A valid thread_id is required.")

    thread_id = thread_id.strip()

    if len(thread_id) > 128:
        raise ValueError("thread_id cannot exceed 128 characters.")

    agent = get_bizbuddy_agent()

    return agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": question.strip(),
                }
            ]
        },
        config={
            "configurable": {
                "thread_id": thread_id,
            }
        },
    )


def ask_business_question(question: str, thread_id: str) -> str:
    """Return the final natural-language answer from the agent."""

    result = run_agent(question, thread_id)
    final_message = result["messages"][-1]

    content = final_message.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict) and "text" in block
        )

    return str(content)
