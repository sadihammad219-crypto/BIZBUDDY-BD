# BIZBUDDY BD — Data Dictionary

## 1. Overview

BIZBUDDY BD uses four primary datasets to support
business analytics, demand forecasting, inventory
monitoring, anomaly detection and customer feedback
analysis.

All monetary values are represented in Bangladeshi Taka (BDT).

## 2. Dataset: sales.csv

Purpose: Store individual product-line sales records.

| Column | Data Type | Description | Validation |
|---|---|---|---|
| sale_id | string | Unique sales record ID | Unique, required |
| transaction_id | string | Groups items in one transaction | Required |
| transaction_date | datetime | Date and time of sale | Required |
| product_id | string | Reference to products.csv | Valid product ID |
| quantity | decimal | Number of units sold | Greater than 0 |
| unit_price | decimal | Selling price per unit (BDT) | >= 0 |
| unit_cost | decimal | Cost per unit (BDT) at sale time | >= 0 |
| discount_amount | decimal | Total discount for this line (BDT) | >= 0 |

Business calculations:

- Gross revenue = quantity * unit_price
- Net revenue = gross revenue - discount_amount
- Cost of goods sold = quantity * unit_cost
- Gross profit = net revenue - cost of goods sold

Note: A transaction may contain multiple sales records.
The unit price and unit cost are preserved at the time of sale.

## 3. Dataset: products.csv

Purpose: Maintain the product catalog.

| Column | Data Type | Description | Validation |
|---|---|---|---|
| product_id | string | Unique product identifier | Unique, required |
| product_name | string | Product name | Required |
| category | string | Product category | Required |
| unit | string | Measurement unit | Required |

Example units: pcs, kg, gram, litre, pack.

## 4. Dataset: inventory.csv

Purpose: Maintain historical inventory snapshots.

| Column | Data Type | Description | Validation |
|---|---|---|---|
| product_id | string | Reference to products.csv | Valid product ID |
| snapshot_date | date | Date of inventory snapshot | Required |
| stock_on_hand | decimal | Available stock quantity | >= 0 |
| reorder_level | decimal | Minimum desired stock level | >= 0 |
| lead_time_days | integer | Expected supplier delivery time | >= 0 |

Composite key: product_id + snapshot_date.

Each record represents a product's stock position
on a particular date.

## 5. Dataset: feedback.csv

Purpose: Store customer reviews and feedback.

| Column | Data Type | Description | Validation |
|---|---|---|---|
| feedback_id | string | Unique feedback identifier | Unique, required |
| feedback_date | date | Date feedback was received | Required |
| product_id | string | Reference to products.csv | Valid product ID |
| review_text | string | Customer review text | Non-empty |
| language | string | Review language | bn, en, mixed, unknown |
| sentiment_label | string | Verified sentiment label | positive, negative, neutral, or empty |

Note:
- Empty sentiment_label means the record is unlabeled.
- Labels used for model evaluation must be verified.
- Model predictions must not be treated as ground-truth labels.

## 6. Dataset Relationships

products.product_id is the primary product reference.

- sales.product_id -> products.product_id
- inventory.product_id -> products.product_id
- feedback.product_id -> products.product_id

A product can have multiple sales records,
inventory snapshots and customer feedback records.

## 7. Data Quality Rules

1. Required fields must not contain missing values.
2. Primary identifiers must be unique.
3. Foreign keys must reference existing products.
4. Sales quantity must be greater than zero.
5. Monetary values must not be negative.
6. Discount must not exceed gross line revenue.
7. Inventory quantities must not be negative.
8. Inventory snapshots must not contain duplicate
   product_id and snapshot_date combinations.
9. Feedback text must not be empty.
10. Dates must follow consistent ISO formats.

## 8. Data Provenance

The project will use:

- Public retail datasets.
- Synthetic data generated for development and testing.
- Authorized anonymized business records, if available.

Synthetic records must be clearly identified
and must not be presented as real business transactions.

Raw datasets and processed datasets will be kept separate.

## 9. Dataset Usage

| Dataset | Main Applications |
|---|---|
| sales.csv | Sales Analytics, Forecasting, Anomaly Detection |
| products.csv | Product and Category Analysis |
| inventory.csv | Inventory Risk, Reorder Suggestions |
| feedback.csv | Sentiment Analysis, Customer Insights |

## 10. Important Design Decisions

- Product identifiers connect the four datasets.
- Sales records preserve historical prices and costs.
- Inventory is stored as dated snapshots.
- Monetary calculations are performed by Python functions.
- Customer feedback labels require verification.
- Data processing must preserve the distinction
  between synthetic and real observations.
