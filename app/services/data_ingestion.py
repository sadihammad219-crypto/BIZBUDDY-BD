
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


class DataValidationError(ValueError):
    """Raised when a retail dataset fails validation."""


@dataclass
class RetailDataset:
    products: pd.DataFrame
    sales: pd.DataFrame
    inventory: pd.DataFrame
    feedback: pd.DataFrame


REQUIRED_COLUMNS = {
    "products": [
        "product_id",
        "product_name",
        "category",
        "unit",
    ],
    "sales": [
        "sale_id",
        "transaction_id",
        "transaction_date",
        "product_id",
        "quantity",
        "unit_price",
        "unit_cost",
        "discount_amount",
    ],
    "inventory": [
        "product_id",
        "snapshot_date",
        "stock_on_hand",
        "reorder_level",
        "lead_time_days",
    ],
    "feedback": [
        "feedback_id",
        "feedback_date",
        "product_id",
        "review_text",
        "language",
        "sentiment_label",
    ],
}


DATE_COLUMNS = {
    "sales": ["transaction_date"],
    "inventory": ["snapshot_date"],
    "feedback": ["feedback_date"],
}


NUMERIC_COLUMNS = {
    "sales": [
        "quantity",
        "unit_price",
        "unit_cost",
        "discount_amount",
    ],
    "inventory": [
        "stock_on_hand",
        "reorder_level",
        "lead_time_days",
    ],
}


STRING_COLUMNS = {
    "products": [
        "product_id",
        "product_name",
        "category",
        "unit",
    ],
    "sales": [
        "sale_id",
        "transaction_id",
        "product_id",
    ],
    "inventory": ["product_id"],
    "feedback": [
        "feedback_id",
        "product_id",
        "review_text",
        "language",
        "sentiment_label",
    ],
}


PRIMARY_KEYS = {
    "products": ["product_id"],
    "sales": ["sale_id"],
    "feedback": ["feedback_id"],
}


def read_dataset(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Load the four required CSV datasets."""

    filenames = {
        "products": "products.csv",
        "sales": "sales.csv",
        "inventory": "inventory.csv",
        "feedback": "feedback.csv",
    }

    frames = {}

    for name, filename in filenames.items():
        path = data_dir / filename

        if not path.is_file():
            raise DataValidationError(
                f"Missing required file: {path}"
            )

        try:
            frame = pd.read_csv(path)
        except (OSError, UnicodeError, pd.errors.ParserError) as exc:
            raise DataValidationError(
                f"Could not read {filename}: {exc}"
            ) from exc

        missing_columns = (
            set(REQUIRED_COLUMNS[name]) - set(frame.columns)
        )

        if missing_columns:
            raise DataValidationError(
                f"{filename} is missing columns: "
                f"{sorted(missing_columns)}"
            )

        frames[name] = frame

    return frames


def normalize_dataset(
    frames: dict[str, pd.DataFrame],
) -> list[str]:
    """Normalize strings, dates and numerical columns."""

    issues = []

    for name, frame in frames.items():

        # Normalize string fields.
        for column in STRING_COLUMNS[name]:
            frame[column] = (
                frame[column]
                .astype("string")
                .str.strip()
            )

        # Blank sentiment labels represent unlabeled feedback.
        if name == "feedback":
            frame["sentiment_label"] = (
                frame["sentiment_label"]
                .replace("", pd.NA)
                .str.lower()
            )

            frame["language"] = frame["language"].str.lower()

        # Parse dates.
        for column in DATE_COLUMNS.get(name, []):
            original = frame[column]
            parsed = pd.to_datetime(
                original,
                errors="coerce",
            )

            invalid = original.notna() & parsed.isna()

            if invalid.any():
                issues.append(
                    f"{name}.{column} contains invalid dates "
                    f"at rows: {invalid[invalid].index[:5].tolist()}"
                )

            frame[column] = parsed

        # Convert numerical fields.
        for column in NUMERIC_COLUMNS.get(name, []):
            original = frame[column]
            converted = pd.to_numeric(
                original,
                errors="coerce",
            )

            invalid = original.notna() & converted.isna()

            if invalid.any():
                issues.append(
                    f"{name}.{column} contains invalid numbers "
                    f"at rows: {invalid[invalid].index[:5].tolist()}"
                )

            frame[column] = converted

    return issues


def validate_dataset(
    frames: dict[str, pd.DataFrame],
) -> list[str]:
    """Apply business rules and relational validation."""

    issues = []

    required_value_columns = {
        "products": REQUIRED_COLUMNS["products"],
        "sales": REQUIRED_COLUMNS["sales"],
        "inventory": REQUIRED_COLUMNS["inventory"],
        "feedback": [
            column
            for column in REQUIRED_COLUMNS["feedback"]
            if column != "sentiment_label"
        ],
    }

    # Check required values.
    for name, columns in required_value_columns.items():
        frame = frames[name]

        for column in columns:
            missing = frame[column].isna()

            if pd.api.types.is_string_dtype(frame[column]):
                missing |= frame[column].eq("")

            if missing.any():
                issues.append(
                    f"{name}.{column} has "
                    f"{int(missing.sum())} missing values."
                )

    # Check primary keys.
    for name, columns in PRIMARY_KEYS.items():
        frame = frames[name]

        for column in columns:
            duplicates = frame[column].duplicated(keep=False)

            if duplicates.any():
                issues.append(
                    f"{name}.{column} has duplicate values. "
                    f"Examples: "
                    f"{frame.loc[duplicates, column].head(5).tolist()}"
                )

    # Check inventory composite key.
    inventory_duplicates = frames["inventory"].duplicated(
        subset=["product_id", "snapshot_date"],
        keep=False,
    )

    if inventory_duplicates.any():
        issues.append(
            "inventory has duplicate product_id and "
            "snapshot_date combinations."
        )

    # Check foreign-key relationships.
    product_ids = set(
        frames["products"]["product_id"].dropna()
    )

    for name in ["sales", "inventory", "feedback"]:
        unknown = (
            set(frames[name]["product_id"].dropna())
            - product_ids
        )

        if unknown:
            issues.append(
                f"{name} references unknown product IDs: "
                f"{sorted(unknown)[:5]}"
            )

    # Sales constraints.
    sales = frames["sales"]

    if (sales["quantity"] <= 0).any():
        issues.append("sales.quantity must be greater than zero.")

    for column in ["unit_price", "unit_cost", "discount_amount"]:
        if (sales[column] < 0).any():
            issues.append(f"sales.{column} cannot be negative.")

    gross_revenue = sales["quantity"] * sales["unit_price"]

    if (sales["discount_amount"] > gross_revenue + 0.01).any():
        issues.append(
            "Sales discount cannot exceed gross line revenue."
        )

    # Inventory constraints.
    inventory = frames["inventory"]

    for column in [
        "stock_on_hand",
        "reorder_level",
        "lead_time_days",
    ]:
        if (inventory[column] < 0).any():
            issues.append(f"inventory.{column} cannot be negative.")

    lead_times = inventory["lead_time_days"].dropna()

    if (lead_times % 1 != 0).any():
        issues.append(
            "inventory.lead_time_days must contain whole numbers."
        )

    # Feedback constraints.
    feedback = frames["feedback"]

    allowed_languages = {"bn", "en", "mixed", "unknown"}
    allowed_sentiments = {"positive", "negative", "neutral"}

    invalid_languages = (
        set(feedback["language"].dropna())
        - allowed_languages
    )

    if invalid_languages:
        issues.append(
            f"Unsupported feedback languages: {invalid_languages}"
        )

    invalid_sentiments = (
        set(feedback["sentiment_label"].dropna())
        - allowed_sentiments
    )

    if invalid_sentiments:
        issues.append(
            f"Unsupported sentiment labels: {invalid_sentiments}"
        )

    return issues


def load_retail_dataset(
    data_dir: str | Path,
) -> RetailDataset:
    """Load, normalize and validate all retail datasets."""

    data_dir = Path(data_dir)

    frames = read_dataset(data_dir)

    issues = normalize_dataset(frames)
    issues.extend(validate_dataset(frames))

    if issues:
        formatted_issues = "\n".join(
            f"- {issue}" for issue in issues
        )

        raise DataValidationError(
            "Dataset validation failed:\n" + formatted_issues
        )

    return RetailDataset(
        products=frames["products"],
        sales=frames["sales"],
        inventory=frames["inventory"],
        feedback=frames["feedback"],
    )


def get_dataset_summary(
    dataset: RetailDataset,
) -> dict[str, int]:
    """Return record counts for each dataset."""

    return {
        "products": len(dataset.products),
        "sales": len(dataset.sales),
        "inventory": len(dataset.inventory),
        "feedback": len(dataset.feedback),
    }
