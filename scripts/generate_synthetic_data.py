
from __future__ import annotations

import argparse
import csv
import math
import random

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Product:
    product_id: str
    product_name: str
    category: str
    unit: str
    unit_price: float
    unit_cost: float
    avg_daily_demand: float


PRODUCTS = [
    Product("P001", "Miniket Rice", "Staples", "kg", 78, 68, 35),
    Product("P002", "Nazirshail Rice", "Staples", "kg", 92, 80, 18),
    Product("P003", "Masoor Dal", "Groceries", "kg", 135, 120, 12),
    Product("P004", "Moong Dal", "Groceries", "kg", 155, 138, 8),
    Product("P005", "Soybean Oil", "Cooking Essentials", "litre", 175, 158, 15),
    Product("P006", "Sugar", "Cooking Essentials", "kg", 132, 120, 10),
    Product("P007", "Salt", "Cooking Essentials", "kg", 38, 30, 8),
    Product("P008", "Atta", "Staples", "kg", 65, 55, 12),
    Product("P009", "Tea 200g", "Beverages", "pack", 125, 105, 6),
    Product("P010", "Milk Powder 500g", "Dairy", "pack", 420, 390, 3),
    Product("P011", "Eggs", "Dairy", "pcs", 13, 11, 35),
    Product("P012", "Potato", "Vegetables", "kg", 38, 29, 18),
    Product("P013", "Onion", "Vegetables", "kg", 70, 60, 16),
    Product("P014", "Garlic", "Vegetables", "kg", 190, 165, 5),
    Product("P015", "Bath Soap", "Personal Care", "bar", 50, 41, 9),
    Product("P016", "Detergent Powder 500g", "Household", "pack", 75, 64, 7),
    Product("P017", "Shampoo Sachet", "Personal Care", "sachet", 5, 4, 22),
    Product("P018", "Toothpaste 100g", "Personal Care", "tube", 125, 108, 4),
    Product("P019", "Biscuits", "Snacks", "pack", 20, 16, 16),
    Product("P020", "Instant Noodles", "Snacks", "pack", 25, 21, 14),
    Product("P021", "Bottled Water", "Beverages", "bottle", 25, 18, 12),
    Product("P022", "Soft Drink", "Beverages", "bottle", 40, 32, 8),
    Product("P023", "Tissue Box", "Household", "box", 85, 70, 3),
    Product("P024", "Spice Mix", "Cooking Essentials", "pack", 35, 28, 8),
]


REVIEW_TEMPLATES = {
    "bn": {
        "positive": [
            "পণ্যের মান খুব ভালো, আবার কিনব।",
            "দাম অনুযায়ী মান সন্তোষজনক।",
            "সময়মতো পেয়েছি, পণ্য ভালো ছিল।",
            "ব্যবহার করে ভালো লেগেছে।",
        ],
        "neutral": [
            "পণ্য মোটামুটি, তবে আরও ভালো হতে পারত।",
            "প্যাকেজিং ঠিক ছিল, মান সাধারণ।",
            "দাম স্বাভাবিক, বিশেষ কিছু নয়।",
            "পণ্য পেয়েছি, এখনো বিস্তারিত মতামত নেই।",
        ],
        "negative": [
            "পণ্যের মান ভালো নয়, আমি সন্তুষ্ট নই।",
            "পণ্যটি ক্ষতিগ্রস্ত অবস্থায় পেয়েছি।",
            "দামের তুলনায় মান খারাপ।",
            "আবার কেনার সম্ভাবনা কম।",
        ],
    },
    "en": {
        "positive": [
            "Excellent product quality. I will buy again.",
            "Good value for money and highly recommended.",
            "Received the product on time. Very satisfied.",
            "The product works exactly as expected.",
        ],
        "neutral": [
            "The product is average, nothing special.",
            "Packaging was okay and quality was acceptable.",
            "Fair price, but there is room for improvement.",
            "Received the item. I have no strong opinion yet.",
        ],
        "negative": [
            "Poor product quality. I am not satisfied.",
            "The item arrived damaged.",
            "Not worth the price. Very disappointing.",
            "I probably will not purchase this again.",
        ],
    },
    "mixed": {
        "positive": [
            "পণ্যের মান ভালো ছিল, definitely worth the price.",
            "দ্রুত পেয়েছি and the quality is excellent.",
        ],
        "neutral": [
            "পণ্য পেয়েছি, quality মোটামুটি।",
            "Packaging ভালো ছিল, but nothing special.",
        ],
        "negative": [
            "পণ্যের মান ভালো না, very disappointed.",
            "Delivery অনেক দেরি হয়েছে and I am not satisfied.",
        ],
    },
}


def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict],
) -> None:
    """Write records to a UTF-8 CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_products() -> list[dict]:
    return [
        {
            "product_id": p.product_id,
            "product_name": p.product_name,
            "category": p.category,
            "unit": p.unit,
        }
        for p in PRODUCTS
    ]


def generate_sales_and_inventory(
    start_date: date,
    days: int,
    rng: random.Random,
) -> tuple[list[dict], list[dict]]:

    products = {p.product_id: p for p in PRODUCTS}

    stock = {
        p.product_id: math.ceil(p.avg_daily_demand * 16)
        for p in PRODUCTS
    }

    reorder_levels = {
        p.product_id: math.ceil(p.avg_daily_demand * 7)
        for p in PRODUCTS
    }

    lead_times = {
        p.product_id: rng.randint(2, 6)
        for p in PRODUCTS
    }

    # Each pending order stores (arrival date, incoming quantity).
    pending_arrivals: dict[str, tuple[date, int] | None] = {
        p.product_id: None for p in PRODUCTS
    }

    sales_rows = []
    inventory_rows = []
    sale_counter = 1

    for day_index in range(days):
        current_date = start_date + timedelta(days=day_index)

        daily_actual = {}
        daily_discount_rates = {}

        # Weekly and annual demand patterns.
        weekday_factor = {
            4: 1.12,  # Friday
            5: 1.08,  # Saturday
        }.get(current_date.weekday(), 1.0)

        annual_factor = (
            1.0 + 0.06 * math.sin(2 * math.pi * day_index / 365.25)
        )

        trend_factor = 1.0 + 0.00012 * day_index

        # Generate demand and update inventory.
        for product in PRODUCTS:
            pid = product.product_id

            pending = pending_arrivals[pid]

            # Receive supplier delivery if its lead time has passed.
            if pending is not None and pending[0] <= current_date:
                stock[pid] += pending[1]
                pending_arrivals[pid] = None

            promotion = rng.random() < 0.04

            expected_demand = (
                product.avg_daily_demand
                * weekday_factor
                * annual_factor
                * trend_factor
                * (1.18 if promotion else 1.0)
            )

            demand = max(
                0,
                round(
                    rng.gauss(
                        expected_demand,
                        max(1.0, math.sqrt(expected_demand) * 0.65),
                    )
                ),
            )

            # Actual sales cannot exceed available stock.
            actual_quantity = min(demand, stock[pid])
            stock[pid] -= actual_quantity

            daily_actual[pid] = actual_quantity

            daily_discount_rates[pid] = (
                rng.uniform(0.05, 0.10)
                if promotion
                else rng.choice([0.0, 0.0, 0.01, 0.02])
            )

            # Record end-of-day stock.
            inventory_rows.append({
                "product_id": pid,
                "snapshot_date": current_date.isoformat(),
                "stock_on_hand": stock[pid],
                "reorder_level": reorder_levels[pid],
                "lead_time_days": lead_times[pid],
            })

            # Place a replenishment order when stock is low.
            if stock[pid] <= reorder_levels[pid]:
                if pending_arrivals[pid] is None:
                    target_stock = math.ceil(
                        product.avg_daily_demand * 21
                    )

                    order_quantity = max(
                        target_stock - stock[pid],
                        math.ceil(product.avg_daily_demand * 5),
                    )

                    arrival_date = current_date + timedelta(
                        days=lead_times[pid]
                    )

                    pending_arrivals[pid] = (
                        arrival_date,
                        order_quantity,
                    )

        # Create customer baskets for the day's actual sales.
        total_units = sum(daily_actual.values())

        if total_units == 0:
            continue

        transaction_count = max(
            1,
            min(250, round(total_units / 4.0)),
        )

        baskets = defaultdict(lambda: defaultdict(int))

        for pid, quantity in daily_actual.items():
            for _ in range(quantity):
                transaction_index = rng.randrange(transaction_count)
                baskets[transaction_index][pid] += 1

        transaction_times = [
            datetime.combine(
                current_date,
                time(
                    hour=rng.randint(8, 21),
                    minute=rng.randint(0, 59),
                    second=rng.randint(0, 59),
                ),
            )
            for _ in range(transaction_count)
        ]

        # Convert baskets into individual product sales lines.
        for transaction_index in sorted(baskets):
            transaction_id = (
                f"TX-{current_date:%Y%m%d}-{transaction_index + 1:04d}"
            )

            transaction_date = transaction_times[
                transaction_index
            ].isoformat(timespec="seconds")

            for pid in sorted(baskets[transaction_index]):
                product = products[pid]
                quantity = baskets[transaction_index][pid]

                discount_rate = daily_discount_rates[pid]

                discount = round(
                    quantity * product.unit_price * discount_rate,
                    2,
                )

                sales_rows.append({
                    "sale_id": f"SALE-{sale_counter:08d}",
                    "transaction_id": transaction_id,
                    "transaction_date": transaction_date,
                    "product_id": pid,
                    "quantity": quantity,
                    "unit_price": f"{product.unit_price:.2f}",
                    "unit_cost": f"{product.unit_cost:.2f}",
                    "discount_amount": f"{discount:.2f}",
                })

                sale_counter += 1

    return sales_rows, inventory_rows


def generate_feedback(
    start_date: date,
    days: int,
    feedback_count: int,
    rng: random.Random,
) -> list[dict]:

    feedback_rows = []

    languages = ["bn", "en", "mixed"]
    sentiments = ["positive", "neutral", "negative"]

    for index in range(feedback_count):
        product = rng.choice(PRODUCTS)

        language = rng.choices(
            languages,
            weights=[45, 45, 10],
            k=1,
        )[0]

        sentiment = rng.choices(
            sentiments,
            weights=[55, 25, 20],
            k=1,
        )[0]

        review_text = rng.choice(
            REVIEW_TEMPLATES[language][sentiment]
        )

        feedback_date = start_date + timedelta(
            days=rng.randrange(days)
        )

        feedback_rows.append({
            "feedback_id": f"FB-{index + 1:06d}",
            "feedback_date": feedback_date.isoformat(),
            "product_id": product.product_id,
            "review_text": review_text,
            "language": language,
            "sentiment_label": sentiment,
        })

    return feedback_rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic retail data for BIZBUDDY BD."
    )

    parser.add_argument(
        "--start-date",
        default="2024-01-01",
        help="Dataset start date in YYYY-MM-DD format.",
    )

    parser.add_argument(
        "--days",
        type=int,
        default=730,
        help="Number of historical days to generate.",
    )

    parser.add_argument(
        "--feedback-count",
        type=int,
        default=2500,
        help="Number of customer feedback records.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/sample"),
        help="Output directory for synthetic CSV files.",
    )

    args = parser.parse_args()

    try:
        start_date = date.fromisoformat(args.start_date)
    except ValueError:
        parser.error("--start-date must use YYYY-MM-DD format.")

    if args.days <= 0:
        parser.error("--days must be greater than zero.")

    if args.feedback_count < 0:
        parser.error("--feedback-count cannot be negative.")

    rng = random.Random(args.seed)

    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    products_rows = generate_products()

    sales_rows, inventory_rows = generate_sales_and_inventory(
        start_date=start_date,
        days=args.days,
        rng=rng,
    )

    feedback_rows = generate_feedback(
        start_date=start_date,
        days=args.days,
        feedback_count=args.feedback_count,
        rng=rng,
    )

    write_csv(
        output_dir / "products.csv",
        ["product_id", "product_name", "category", "unit"],
        products_rows,
    )

    write_csv(
        output_dir / "sales.csv",
        [
            "sale_id",
            "transaction_id",
            "transaction_date",
            "product_id",
            "quantity",
            "unit_price",
            "unit_cost",
            "discount_amount",
        ],
        sales_rows,
    )

    write_csv(
        output_dir / "inventory.csv",
        [
            "product_id",
            "snapshot_date",
            "stock_on_hand",
            "reorder_level",
            "lead_time_days",
        ],
        inventory_rows,
    )

    write_csv(
        output_dir / "feedback.csv",
        [
            "feedback_id",
            "feedback_date",
            "product_id",
            "review_text",
            "language",
            "sentiment_label",
        ],
        feedback_rows,
    )

    provenance = f"""# Synthetic Dataset — BIZBUDDY BD

All records in this directory are artificially generated.

Generation script: scripts/generate_synthetic_data.py
Random seed: {args.seed}
Period: {start_date} to {start_date + timedelta(days=args.days - 1)}
Duration: {args.days} days
Feedback count: {args.feedback_count}

The dataset is intended for development, testing,
analytics experiments, and model prototyping.

Do not present synthetic observations as real-world evidence.
"""

    (output_dir / "DATA_PROVENANCE.md").write_text(
        provenance,
        encoding="utf-8",
    )

    print("\nBIZBUDDY BD — Synthetic Data Generation Complete")
    print("-" * 48)
    print(f"Products:   {len(products_rows):,}")
    print(f"Sales:      {len(sales_rows):,}")
    print(f"Inventory:  {len(inventory_rows):,}")
    print(f"Feedback:   {len(feedback_rows):,}")
    print(f"Period:     {start_date} to {start_date + timedelta(days=args.days - 1)}")
    print(f"Output:     {output_dir}")


if __name__ == "__main__":
    main()
