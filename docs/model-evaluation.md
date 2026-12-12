# BizBuddy BD — Model Evaluation Report

## 1. Evaluation Scope

This report documents the recorded evaluation results for the synthetic retail dataset.

Areas covered:

- Sales demand forecasting.
- Inventory risk and reorder calculations.
- Multilingual sentiment classification.
- Automated software tests.

The results are specific to the available dataset and evaluation methodology.

## 2. Dataset

| Dataset | Records |
|---|---:|
| Products | 24 |
| Sales | 214,368 |
| Inventory snapshots | 17,520 |
| Customer feedback | 2,500 |

Source date range: 9 December 2024 – 8 December 2026.

## 3. Sales Forecasting

### Model

Random Forest Regressor.

### Features

- Product ID, category and unit.
- Lagged demand at 1, 7, 14 and 28 days.
- Rolling demand statistics.
- Calendar and cyclical time features.

### Methodology

A chronological split reserves the final 90 calendar days for testing.

The Seasonal Naive baseline uses lag-7 demand.

### Recorded results

| Metric | Seasonal Naive | Random Forest |
|---|---:|---:|
| MAE | 2.61759 | 1.93756 |
| RMSE | 3.46317 | 2.60635 |
| WAPE | 19.0473% | 14.09896% |

The Random Forest model performed better than the Seasonal Naive baseline across the reported metrics.

MAE measures average absolute prediction error. RMSE gives greater weight to larger errors. WAPE expresses total absolute prediction error relative to total actual demand.

These results do not guarantee future forecasting performance on real retail data.

## 4. Inventory Risk Evaluation

The inventory risk engine combines:

- Latest stock snapshots.
- Historical daily demand.
- Future demand forecasts.
- Supplier lead time.
- Safety stock calculations.

### Risk distribution

| Risk | Products |
|---|---:|
| CRITICAL | 3 |
| HIGH | 0 |
| MEDIUM | 15 |
| LOW | 6 |
| Total | 24 |

### Integrity checks

The report was checked for:

- Duplicate product entries.
- Missing values.
- Negative stock.
- Invalid risk labels.
- Suggested reorder quantity mismatches.

The recorded validation found no duplicate products, missing values, negative stock or invalid labels. Reorder quantity mismatches were zero.

Risk categories are planning indicators based on the demand and lead-time assumptions. They are not guarantees of future stockout outcomes.

## 5. Sentiment Evaluation

### Model

`CobuildX-AI/cbx-indic-sentiment-classifier-36M`

The model classifies feedback as positive, negative or neutral.

### Recorded results

| Metric | Result |
|---|---:|
| Feedback records | 2,500 |
| Agreement with synthetic reference labels | 67.60% |
| Mean prediction confidence | 0.8809 |

### Agreement by language

| Language | Agreement |
|---|---:|
| Bangla | 63.92% |
| English | 71.13% |
| Mixed | 69.26% |

### Prediction distribution

| Sentiment | Records |
|---|---:|
| Positive | 1,524 |
| Negative | 670 |
| Neutral | 306 |

The labels used for comparison are synthetic reference labels. Agreement does not represent independently verified real-world sentiment accuracy.

Prediction confidence is not proof that a prediction is correct.

## 6. Anomaly Detection

The project contains business-level and product-level sales anomaly detection.

The generated artifacts include anomaly scores, classifications and visualization reports.

No independently verified precision, recall or F1 score is recorded here. Anomaly results should be treated as investigation signals rather than confirmed fraud or business errors.

## 7. Automated Software Testing

Latest recorded test execution:

`115 passed in 109.98 seconds`

Coverage highlights:

| Component | Coverage |
|---|---:|
| Agent implementation | 100% |
| Agent analytical tools | 100% |
| API route modules | 100% |
| Combined app and scripts scope | 42% |

The combined coverage includes CLI scripts and service modules with different execution paths. The figure should not be interpreted as the coverage of the API or agent alone.

## 8. Limitations

- The retail dataset is synthetic.
- Forecasting performance may differ on real retail data.
- Inventory predictions rely on historical demand and supplier assumptions.
- Sentiment classifications may contain errors.
- Synthetic label agreement is not verified real-world accuracy.
- Anomaly detection requires further validation against independently labelled events.
- The Groq model's external behaviour is not measured by local unit tests.

## 9. Recommended Future Evaluation

For a real retailer deployment:

1. Evaluate forecasting across multiple rolling holdout periods.
2. Compare against seasonal and moving-average baselines.
3. Measure inventory risk against actual stockout outcomes.
4. Obtain independently annotated Bangla and English reviews.
5. Review AI-generated recommendations with business users.
6. Monitor API reliability, latency, data quality and model usage.
