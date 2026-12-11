from datetime import date

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.feedback import (
    FeedbackListResponse,
    FeedbackResponse,
    FeedbackSummaryResponse,
    SentimentLabel,
)
from app.services import feedback_queries


router = APIRouter(
    prefix="/api/v1/feedback",
    tags=["Customer Feedback"],
)


def validate_date_range(
    start_date: date | None,
    end_date: date | None,
) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date cannot be later than end_date.",
        )


def handle_service_error(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Feedback service unavailable: {exc}",
    )


# Static summary route before dynamic feedback_id route.
@router.get(
    "/summary",
    response_model=FeedbackSummaryResponse,
)
def feedback_summary(
    product_id: str | None = Query(default=None, min_length=1),
    language: str | None = Query(default=None, min_length=1),
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    try:
        return feedback_queries.get_feedback_summary(
            product_id=product_id,
            language=language,
            start_date=start_date,
            end_date=end_date,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise handle_service_error(exc) from exc


@router.get("", response_model=FeedbackListResponse)
def list_feedback(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    product_id: str | None = Query(default=None, min_length=1),
    language: str | None = Query(default=None, min_length=1),
    sentiment: SentimentLabel | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    try:
        items, total = feedback_queries.list_feedback(
            limit=limit,
            offset=offset,
            product_id=product_id,
            language=language,
            sentiment=sentiment,
            start_date=start_date,
            end_date=end_date,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise handle_service_error(exc) from exc

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/{feedback_id}",
    response_model=FeedbackResponse,
)
def get_feedback(feedback_id: str):
    try:
        feedback = feedback_queries.get_feedback(feedback_id)
    except (FileNotFoundError, ValueError) as exc:
        raise handle_service_error(exc) from exc

    if feedback is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found.",
        )

    return feedback
