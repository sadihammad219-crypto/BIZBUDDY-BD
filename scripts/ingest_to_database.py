from pathlib import Path

from app.services.data_ingestion import (
    get_dataset_summary,
    load_retail_dataset,
)
from app.services.database import (
    DEFAULT_DATABASE_PATH,
    replace_retail_dataset,
)


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "sample"


def main() -> None:
    print("BIZBUDDY BD — SQLITE DATA INGESTION")
    print("=" * 45)

    print("\nLoading and validating source datasets...")

    dataset = load_retail_dataset(DATA_DIR)

    source_summary = get_dataset_summary(dataset)

    print("\nValidated source records:")

    for name, count in source_summary.items():
        print(f"{name.capitalize():12}: {count:,}")

    print("\nWriting validated data to SQLite...")

    database_summary = replace_retail_dataset(
        dataset,
        DEFAULT_DATABASE_PATH,
    )

    print("\nDATABASE RECORD SUMMARY")
    print("-" * 35)

    for name, count in database_summary.items():
        print(f"{name.capitalize():12}: {count:,}")

    print(f"\nDatabase created: {DEFAULT_DATABASE_PATH}")
    print("\nSQLite data ingestion completed successfully.")


if __name__ == "__main__":
    main()
