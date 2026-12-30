# BizBuddy BD

### AI-Powered Business Intelligence for Bangladeshi Retail Businesses

BizBuddy BD is an AI-powered retail business intelligence platform designed to help Bangladeshi retailers understand sales performance, monitor inventory, analyze customer feedback and make data-informed business decisions.

It combines business analytics, machine learning, multilingual sentiment analysis and a Groq-powered AI assistant in one application.


![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) ![LangGraph](https://img.shields.io/badge/LangGraph-0F766E?style=flat-square) ![Scikit-learn](https://img.shields.io/badge/Scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

## Project at a glance

BizBuddy BD is an end-to-end AI/ML and backend engineering portfolio project. The system combines data engineering, demand forecasting, inventory intelligence, sentiment analysis, a conversational AI agent and an interactive dashboard.

| Recorded evidence | Result |
| :--- | :--- |
| Synthetic sales dataset | **214,368 records** |
| Demand forecasting WAPE | **19.05% → 14.10%** (seasonal naive vs. Random Forest on the recorded chronological test split) |
| AI assistant | **11 read-only analytical tools** with persistent conversation memory |
| Automated tests | **115 passed** in the documented project evaluation |

**Review the implementation:** [Architecture](docs/architecture.md) · [Model evaluation](docs/model-evaluation.md) · [Deployment guide](docs/deployment.md) · [Tests](tests/) · [Data provenance](data/sample/DATA_PROVENANCE.md)

All business metrics and model results are from a synthetic portfolio dataset, not commercial client outcomes or guaranteed real-world performance. The project includes local/Docker deployment instructions; production hardening is still required.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Core Features](#2-core-features)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [Dataset and Business Analytics](#5-dataset-and-business-analytics)
6. [Machine Learning](#6-machine-learning)
7. [AI Business Assistant](#7-ai-business-assistant)
8. [Application Modules](#8-application-modules)
9. [Docker Deployment](#9-docker-deployment)
10. [Local Development](#10-local-development)
11. [API Documentation](#11-api-documentation)
12. [Testing and Evaluation](#12-testing-and-evaluation)
13. [Project Structure](#13-project-structure)
14. [Documentation](#14-documentation)
15. [Security and Persistence](#15-security-and-persistence)
16. [Limitations](#16-limitations)
17. [Development Roadmap](#17-development-roadmap)

---

## 1. Project Overview

Retail businesses generate valuable data through sales transactions, inventory movements and customer feedback. However, these datasets are often disconnected, making it difficult to understand business performance and identify operational problems.

BizBuddy BD addresses this challenge through a unified business intelligence platform.

The application provides:

- Business performance monitoring.
- Sales and profitability analytics.
- Product and category performance comparisons.
- Demand forecasting.
- Inventory risk and replenishment analysis.
- Bangla and English customer sentiment analysis.
- Conversational business intelligence using an AI agent.

The system uses a FastAPI backend, Streamlit frontend and SQLite database.

## 2. Core Features

| Module | Features |
|---|---|
| Business Analytics | Revenue, gross profit, discounts, transactions and KPIs |
| Sales Intelligence | Sales trends, product rankings and category comparisons |
| Inventory Intelligence | Stock coverage, reorder points, stockout estimates and reorder suggestions |
| Customer Intelligence | Feedback filtering and sentiment analysis |
| Machine Learning | Sales forecasting, inventory risk and anomaly detection |
| NLP | Multilingual Bangla/English sentiment classification |
| AI Assistant | Natural-language business questions and tool calling |
| Persistent Memory | SQLite-backed AI conversation history |
| REST API | Structured endpoints and Pydantic validation |
| Dashboard | Interactive Streamlit application |

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| Programming Language | Python 3.13 |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit, Plotly |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, Random Forest |
| NLP | Transformers, PyTorch, Hugging Face |
| AI Agent | LangChain, LangGraph, LangChain-Groq |
| LLM Provider | Groq API |
| Database | SQLite |
| Agent Memory | LangGraph SQLite Checkpointer |
| Dependency Management | uv |
| Testing | Pytest, Pytest-Cov |
| Containerization | Docker, Docker Compose |

The Docker runtime uses a separate hash-locked dependency file. The full ML training stack is not installed in the web runtime containers.

## 4. System Architecture

```mermaid
flowchart TB
    USER["Retail Business User"]

    subgraph FRONTEND["Streamlit Frontend"]
        UI["Dashboard Application"]
        PAGES["Overview | Sales | Inventory<br/>Customers | AI Assistant"]
        CLIENT["HTTP API Client"]
        UI --> PAGES --> CLIENT
    end

    subgraph BACKEND["FastAPI Backend"]
        API["REST API"]
        SERVICES["Business and Analytics Services"]
        AGENT["LangChain AI Agent"]
        TOOLS["11 Analytical Tools"]

        API --> SERVICES
        API --> AGENT
        AGENT --> TOOLS
        TOOLS --> SERVICES
    end

    subgraph STORAGE["Data Layer"]
        DB[("SQLite Business Database")]
        MEMORY[("SQLite Agent Memory")]
        CSV["Processed Analytics"]
        FORECAST["Demand Forecasts"]
        SENTIMENT["Sentiment Predictions"]
    end

    GROQ["Groq LLM API"]

    USER --> UI
    CLIENT --> API
    SERVICES --> DB
    SERVICES --> CSV
    SERVICES --> FORECAST
    SERVICES --> SENTIMENT
    AGENT --> MEMORY
    AGENT <--> GROQ
```

### Architectural principles

- Separate frontend and backend services.
- Reusable business logic in service modules.
- Structured API contracts using Pydantic.
- Offline ML processing with precomputed runtime artifacts.
- Read-only analytical tools for the AI assistant.
- Persistent SQLite business and agent data.
- Environment-based secret management.

See [System Architecture](docs/architecture.md).

## 5. Dataset and Business Analytics

The project uses a synthetic retail dataset with four related CSV datasets.

| Dataset | Records |
|---|---:|
| Products | 24 |
| Sales | 214,368 |
| Inventory | 17,520 |
| Customer Feedback | 2,500 |

**Source date range:** 9 December 2024 – 8 December 2026.

### Business analytics results

| Metric | Value |
|---|---:|
| Transactions | 58,806 |
| Sales Units | 239,647 |
| Gross Revenue | BDT 16,465,505.00 |
| Discounts | BDT 174,178.51 |
| Net Revenue | BDT 16,291,326.49 |
| Cost of Goods Sold | BDT 14,271,103.00 |
| Gross Profit | BDT 2,020,223.49 |

These figures are calculated from the project's synthetic sample dataset. They are not actual financial records of a retail business.

## 6. Machine Learning

### 6.1 Sales Demand Forecasting

A Random Forest Regressor forecasts product-level demand using historical demand and calendar-based features.

Feature groups include:

- Lagged demand: 1, 7, 14 and 28 days.
- Rolling mean and standard deviation.
- Product, category and unit.
- Day-of-week and calendar features.
- Cyclical time features.

The evaluation uses a chronological split, reserving the final 90 calendar days for testing.

| Metric | Seasonal Naive | Random Forest |
|---|---:|---:|
| MAE | 2.61759 | 1.93756 |
| RMSE | 3.46317 | 2.60635 |
| WAPE | 19.0473% | 14.09896% |

The Random Forest model outperformed the Seasonal Naive baseline on the recorded evaluation metrics.

### 6.2 Inventory Risk Analysis

The inventory risk engine combines:

- Latest inventory snapshots.
- Historical daily demand.
- Future predicted demand.
- Supplier lead time.
- Safety stock calculations.

It calculates:

- Lead-time demand.
- Safety stock.
- Reorder point.
- Target stock.
- Stock coverage.
- Estimated stockout date.
- Suggested replenishment quantity.

Recorded evaluation across 24 products:

| Risk Level | Products |
|---|---:|
| CRITICAL | 3 |
| HIGH | 0 |
| MEDIUM | 15 |
| LOW | 6 |

### 6.3 Multilingual Sentiment Analysis

The project uses:

`CobuildX-AI/cbx-indic-sentiment-classifier-36M`

The model predicts positive, negative and neutral customer sentiment.

Recorded evaluation:

| Metric | Result |
|---|---:|
| Feedback Records | 2,500 |
| Agreement with Synthetic Reference Labels | 67.60% |
| Mean Prediction Confidence | 0.8809 |

Agreement by language:

| Language | Agreement |
|---|---:|
| Bangla | 63.92% |
| English | 71.13% |
| Mixed | 69.26% |

The reference labels are synthetic. Agreement is not independently verified real-world sentiment accuracy. Prediction confidence is not proof of correctness.

### 6.4 Anomaly Detection

The project includes business-level and product-level sales anomaly detection.

Generated outputs include anomaly scores, anomaly classifications and visualization reports.

Anomaly outputs are investigation signals, not independently confirmed cases of fraud or business errors.

See [Model Evaluation](docs/model-evaluation.md).

## 7. AI Business Assistant

BizBuddy AI is a Groq-powered conversational business intelligence assistant.

**Configured model:** `openai/gpt-oss-120b`

The agent uses 11 analytical tools:

1. `business_overview`
2. `sales_summary`
3. `sales_trends`
4. `product_performance`
5. `category_performance`
6. `list_products`
7. `list_sales`
8. `inventory_summary`
9. `inventory_risks`
10. `feedback_summary`
11. `search_customer_feedback`

Capabilities include:

- Business performance questions.
- Revenue and profit explanations.
- Product and category comparisons.
- Inventory risk analysis.
- Customer feedback summaries.
- Sentiment analysis insights.
- Persistent conversation threads.

The tools are read-only. Business figures must be retrieved from analytical services rather than invented by the LLM.

The AI assistant requires a valid Groq API key.

## 8. Application Modules

The Streamlit application contains five pages:

| Page | Description |
|---|---|
| Business Overview | Main business KPIs and overview |
| Sales | Sales trends and product/category performance |
| Inventory | Stock overview and inventory risk |
| Customers | Feedback filtering and sentiment insights |
| AI Assistant | Conversational business intelligence |

## 9. Docker Deployment

Docker Compose is the recommended way to run the complete application.

### Requirements

- Docker Engine or Docker Desktop.
- Docker Compose.
- A Groq API key for AI assistant functionality.
- Git.

### Step 1: Clone the repository

```bash
git clone https://github.com/sadihammad219-crypto/BIZBUDDY-BD.git
cd BIZBUDDY-BD
```

### Step 2: Configure environment variables

```bash
cp .env.example .env
```

Configure `.env`:

```env
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b

API_PORT=8000
FRONTEND_PORT=8501
```

Never commit `.env` or expose your API key.

### Step 3: Build and start

```bash
docker compose up --build -d --wait
```

On the first startup, the API initializes the SQLite database from the bundled validated source datasets.

Subsequent startups reuse the persistent database.

### Step 4: Access the application

| Service | URL |
|---|---|
| Streamlit Dashboard | http://localhost:8501 |
| FastAPI Root | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| API Health | http://localhost:8000/health |

### Step 5: Check container status

```bash
docker compose ps
```

Both services should report healthy status.

### Step 6: View logs

```bash
docker compose logs -f api
```

```bash
docker compose logs -f frontend
```

### Step 7: Stop the application

```bash
docker compose down
```

Normal shutdown preserves the named database volume.

**Warning:** Do not use `docker compose down -v` unless you intentionally want to delete the persistent business database and agent conversation history.

See [Deployment Guide](docs/deployment.md).

## 10. Local Development

### Requirements

- Python 3.13.
- uv.
- Groq API key for AI assistant functionality.

### Install dependencies

```bash
uv sync --dev
```

Configure the `.env` file using `.env.example`.

### Start FastAPI

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Start Streamlit

Open another terminal:

```bash
uv run streamlit run frontend/streamlit_app.py
```

The local frontend API client defaults to:

`http://127.0.0.1:8000`

### Initialize the SQLite database

For a fresh local database:

```bash
uv run python -m scripts.ingest_to_database
```

This validates and loads the sample datasets.

## 11. API Documentation

FastAPI automatically generates the OpenAPI specification.

- Swagger UI: `/docs`
- OpenAPI JSON: `/openapi.json`
- Health: `/health`

API groups:

| Group | Responsibility |
|---|---|
| Health | Application and database health |
| Products | Product operations |
| Sales | Sales records and summaries |
| Inventory | Inventory and risk analysis |
| Feedback | Customer feedback and sentiment |
| Analytics | Business, product and category analytics |
| Agent | AI business question answering |

Swagger UI is the authoritative reference for endpoint paths, query parameters, request bodies and response schemas.

## 12. Testing and Evaluation

Run the test suite:

```bash
uv run python -m pytest -q
```

Run with coverage:

```bash
uv run python -m pytest -q --cov=app --cov=scripts --cov-report=term-missing
```

Latest recorded execution:

- 115 tests passed.
- Agent implementation: 100% line coverage.
- Agent analytical tools: 100% line coverage.
- API route modules: 100% line coverage.
- Combined `app` and `scripts` coverage: 42%.

The combined coverage includes CLI scripts and service modules that are not all exercised by the same test suite. Coverage must be interpreted according to its measurement scope.

## 13. Project Structure

```text
bizbuddy-bd/
│
├── app/
│   ├── agent/                  # Groq agent and analytical tools
│   ├── api/routes/             # FastAPI endpoints
│   ├── core/                   # Configuration and memory
│   ├── schemas/                # Pydantic schemas
│   └── services/               # Analytics, database and ML services
│
├── data/
│   ├── sample/                 # Synthetic source datasets
│   ├── processed/              # Runtime analytical datasets
│   └── database/               # Local SQLite data (not committed)
│
├── frontend/
│   ├── components/             # Shared UI components
│   ├── lib/                    # Backend API client
│   ├── pages/                  # Five Streamlit pages
│   └── streamlit_app.py
│
├── models/                     # ML artifacts (not in web image)
├── notebooks/                  # Exploratory notebooks
├── reports/
│   ├── forecasting/            # Runtime forecast
│   └── sentiment/               # Runtime predictions
│
├── scripts/                    # Data, ML and deployment scripts
├── tests/                      # Automated test suite
├── docs/
│   ├── architecture.md
│   ├── data-dictionary.md
│   ├── deployment.md
│   └── model-evaluation.md
│
├── Dockerfile
├── compose.yaml
├── .dockerignore
├── .env.example
├── pyproject.toml
├── uv.lock
├── requirements-runtime.in
└── requirements-runtime.txt
```

## 14. Documentation

| File | Purpose |
|---|---|
| [Architecture](docs/architecture.md) | Application structure and data flow |
| [Deployment](docs/deployment.md) | Docker deployment and operations |
| [Model Evaluation](docs/model-evaluation.md) | ML evaluation and limitations |
| [Data Dictionary](docs/data-dictionary.md) | Dataset fields and definitions |

## 15. Security and Persistence

- Groq credentials are supplied through environment variables.
- `.env` is excluded from Git and Docker build context.
- SQLite databases and agent memory are excluded from Git.
- The Docker application runs as a non-root user.
- Runtime dependencies are hash-locked.
- SQLite files are stored in the persistent Docker volume `bizbuddy_bd_data`.
- Normal container recreation and `docker compose down` preserve application data.

Before public production deployment, add HTTPS, authentication, access controls, rate limiting and a suitable backup strategy.

## 16. Limitations

- The bundled retail data is synthetic.
- Forecasting results do not guarantee future business outcomes.
- Inventory risk depends on demand and lead-time assumptions.
- Sentiment predictions can contain classification errors.
- Synthetic reference-label agreement is not verified real-world accuracy.
- AI assistant behaviour depends on the configured Groq model and provider availability.
- The current Compose setup is designed for a single host, not a distributed multi-node deployment.

## 17. Development Roadmap

BizBuddy BD follows the agreed ten-phase development roadmap:

1. Project Foundation
2. Data Engineering
3. Business Analytics
4. Machine Learning
5. Natural Language Processing
6. Backend Development
7. AI Agent Development
8. Frontend Development
9. Testing and Evaluation
10. Deployment and Documentation

---

**BizBuddy BD**
AI-Powered Business Intelligence for Bangladeshi Retail Businesses.
