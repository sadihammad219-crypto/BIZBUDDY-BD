# BizBuddy BD — System Architecture

## 1. Overview

BizBuddy BD is organized into a modular architecture with five major areas:

1. Streamlit frontend.
2. FastAPI backend.
3. Business analytics and data services.
4. Machine learning and NLP workflows.
5. SQLite storage and Groq-powered AI agent.

## 2. Frontend

Entry point: `frontend/streamlit_app.py`

The frontend contains five pages:

- `dashboard.py`: Business overview.
- `sales.py`: Sales analytics.
- `inventory.py`: Inventory monitoring.
- `customers.py`: Customer feedback and sentiment.
- `ai_assistant.py`: Conversational business intelligence.

Shared UI components are in `frontend/components/`.

HTTP communication is centralized in `frontend/lib/api_client.py`.

The API client's `BIZBUDDY_API_URL` setting allows the same frontend code to work locally and inside Docker Compose.

## 3. Backend

Entry point: `app/main.py`

The FastAPI application registers route modules for:

- Health.
- Products.
- Sales.
- Inventory.
- Feedback.
- Analytics.
- Agent chat.

Pydantic schemas define request and response contracts.

Business logic is kept in the service layer rather than embedded directly in route handlers.

## 4. Service Layer

`app/services/` contains:

- Dataset validation and ingestion.
- SQLite database access.
- Sales and product analytics.
- Inventory queries and risk calculations.
- Feedback and sentiment queries.
- Business performance queries.

The services operate on SQLite records and precomputed analytical artifacts.

## 5. Data Architecture

### Source data

`data/sample/` contains synthetic products, sales, inventory and customer feedback datasets.

### Business database

The database schema contains four tables:

- `products`
- `sales`
- `inventory`
- `feedback`

The schema and database lifecycle are implemented in `app/services/database.py`.

Default path:

`data/database/bizbuddy.db`

### Processed analytics

Runtime analytical artifacts in `data/processed/` include:

- `business_metrics.csv`
- `daily_sales.csv`
- `monthly_sales.csv`
- `product_performance.csv`
- `category_performance.csv`
- `daily_product_demand.csv`

### Forecast and sentiment artifacts

- `reports/forecasting/next_30_days_forecast.csv`
- `reports/sentiment/feedback_sentiment_predictions.csv`

The inventory query service combines inventory records, historical demand and forecasts to calculate replenishment recommendations.

The feedback service combines database feedback records with sentiment predictions.

## 6. Machine Learning Workflows

### Forecasting

1. Load and validate source data.
2. Build daily product demand history.
3. Engineer historical and calendar features.
4. Train and evaluate the Random Forest model.
5. Generate future product-level predictions.
6. Save the forecast as a runtime CSV artifact.

### Inventory risk

1. Retrieve inventory snapshots.
2. Calculate recent demand statistics.
3. Read demand forecasts.
4. Calculate lead-time demand and safety stock.
5. Derive reorder point and target stock.
6. Estimate stockout timing and suggested reorder quantity.

### Sentiment

1. Load customer feedback.
2. Load the multilingual classifier.
3. Predict sentiment.
4. Save prediction and confidence metadata.
5. Expose feedback insights through the backend.

## 7. AI Agent Architecture

Implementation:

- `app/agent/agent.py`
- `app/agent/tools.py`
- `app/core/memory.py`

The agent uses LangChain, LangGraph and the configured Groq model.

It exposes 11 read-only analytical tools covering business overview, sales, products, inventory and customer feedback.

Agent checkpoints are stored using LangGraph's SQLite checkpointer.

Memory path:

`data/database/agent_memory.sqlite3`

The business database and conversation memory are separate SQLite files.

## 8. Docker Architecture

Docker Compose runs two services:

| Service | Purpose | Port |
|---|---|---:|
| `api` | FastAPI backend | 8000 |
| `frontend` | Streamlit frontend | 8501 |

Both services use the same application image.

Streamlit calls the backend through the internal Docker DNS address:

`http://api:8000`

The named volume `bizbuddy_bd_data` is mounted at `/app/data/database`.

## 9. Health Checks

The API health endpoint is:

`GET /health`

It checks that the business database exists and contains the required tables.

The Streamlit service uses:

`/_stcore/health`

Compose waits for API health before starting the frontend.

## 10. Design Decisions

- Keep the frontend and backend separate.
- Keep business logic in reusable service modules.
- Use structured Pydantic schemas.
- Keep expensive ML workflows offline.
- Package the necessary runtime outputs with the application.
- Use persistent storage for business records and agent memory.
- Keep credentials outside source control.
- Use a small runtime dependency set compared with the full ML environment.

## 11. Deployment Scope

The current architecture is a single-host Docker Compose deployment.

It is suitable for controlled self-hosting and demonstration. A public multi-user deployment requires HTTPS, authentication, access controls, managed secrets, backups and a more scalable data strategy.
