#!/bin/sh
set -eu

DATABASE_FILE="/app/data/database/bizbuddy.db"

if [ "${BIZBUDDY_SKIP_DB_INIT:-0}" != "1" ]; then
    mkdir -p "$(dirname "$DATABASE_FILE")"

    if [ ! -s "$DATABASE_FILE" ]; then
        echo "No application database found. Initializing from sample data..."
        python -m scripts.ingest_to_database
    else
        echo "Existing application database found. Validating..."

        python - <<'PY'
from app.services.database import get_database_summary

summary = get_database_summary()

empty_tables = [
    table
    for table, count in summary.items()
    if count == 0
]

if empty_tables:
    raise SystemExit(
        f"Database validation failed. Empty tables: {empty_tables}"
    )

print("Database validation successful:")
for table, count in summary.items():
    print(f"  {table}: {count:,}")
PY
    fi
fi

exec "$@"
