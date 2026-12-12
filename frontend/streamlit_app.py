import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st


st.set_page_config(
    page_title="BizBuddy BD",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)


dashboard = st.Page(
    "pages/dashboard.py",
    title="Business Overview",
    icon=":material/dashboard:",
    default=True,
)

sales = st.Page(
    "pages/sales.py",
    title="Sales",
    icon=":material/trending_up:",
)

inventory = st.Page(
    "pages/inventory.py",
    title="Inventory",
    icon=":material/inventory_2:",
)

customers = st.Page(
    "pages/customers.py",
    title="Customers",
    icon=":material/groups:",
)

ai_assistant = st.Page(
    "pages/ai_assistant.py",
    title="AI Assistant",
    icon=":material/smart_toy:",
)

page = st.navigation(
    [dashboard, sales, inventory, customers, ai_assistant],
    position="sidebar",
)

with st.sidebar:
    st.title("🛍️ BizBuddy BD")
    st.caption("AI-Powered Business Intelligence")
    st.divider()

page.run()
