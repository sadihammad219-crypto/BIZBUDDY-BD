
import argparse
import sys
from pathlib import Path

from app.services.data_ingestion import (
    DataValidationError,
    get_dataset_summary,
    load_retail_dataset,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate BIZBUDDY BD retail datasets."
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/sample"),
    )

    args = parser.parse_args()

    try:
        dataset = load_retail_dataset(args.data_dir)
    except DataValidationError as exc:
        print(f"\nDATA VALIDATION FAILED\n{exc}")
        sys.exit(1)

    summary = get_dataset_summary(dataset)

    print("\nBIZBUDDY BD — Data Validation Successful")
    print("-" * 45)

    for name, count in summary.items():
        print(f"{name.capitalize():12}: {count:,} records")

    print("\nAll datasets passed validation.")


if __name__ == "__main__":
    main()
