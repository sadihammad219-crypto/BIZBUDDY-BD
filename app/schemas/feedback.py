from datetime import datetime
from typing import Literal

from pydantic import BaseModel


SentimentLabel = Literal["positive", "negative", "neutral"]


class FeedbackResponse(BaseModel):
    feedback_id: str
    feedback_date: datetime
    product_id: str
    review_text: str
    language: str

    synthetic_reference_label: SentimentLabel | None
    predicted_sentiment: SentimentLabel | None
    confidence: float | None
    model: str | None


class FeedbackListResponse(BaseModel):
    items: list[FeedbackResponse]
    total: int
    limit: int
    offset: int


class FeedbackSummaryResponse(BaseModel):
    total_feedback: int
    language_distribution: dict[str, int]
    synthetic_reference_distribution: dict[str, int]
    predicted_sentiment_distribution: dict[str, int]
    average_prediction_confidence: float | None
    predictions_available: bool
