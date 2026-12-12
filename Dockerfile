FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN groupadd --system --gid 10001 bizbuddy \
    && useradd --system --uid 10001 --gid bizbuddy \
        --create-home --home-dir /home/bizbuddy bizbuddy \
    && mkdir -p \
        /app/scripts \
        /app/data/sample \
        /app/data/processed \
        /app/data/database \
        /app/reports/forecasting \
        /app/reports/sentiment \
    && chown -R bizbuddy:bizbuddy /app /home/bizbuddy

COPY requirements-runtime.txt /tmp/requirements-runtime.txt

RUN pip install --no-cache-dir --require-hashes \
    -r /tmp/requirements-runtime.txt

COPY --chown=bizbuddy:bizbuddy app/ ./app/
COPY --chown=bizbuddy:bizbuddy frontend/ ./frontend/

COPY --chown=bizbuddy:bizbuddy \
    scripts/ingest_to_database.py ./scripts/ingest_to_database.py

COPY --chown=bizbuddy:bizbuddy \
    scripts/docker-entrypoint.sh ./scripts/docker-entrypoint.sh

COPY --chown=bizbuddy:bizbuddy \
    data/sample/ ./data/sample/

COPY --chown=bizbuddy:bizbuddy \
    data/processed/business_metrics.csv \
    data/processed/daily_sales.csv \
    data/processed/monthly_sales.csv \
    data/processed/product_performance.csv \
    data/processed/category_performance.csv \
    data/processed/daily_product_demand.csv \
    ./data/processed/

COPY --chown=bizbuddy:bizbuddy \
    reports/forecasting/next_30_days_forecast.csv \
    ./reports/forecasting/

COPY --chown=bizbuddy:bizbuddy \
    reports/sentiment/feedback_sentiment_predictions.csv \
    ./reports/sentiment/

RUN chmod 755 /app/scripts/docker-entrypoint.sh

USER bizbuddy

EXPOSE 8000 8501

ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
