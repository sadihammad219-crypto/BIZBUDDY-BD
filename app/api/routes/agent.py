import logging
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.agent.agent import ask_business_question
from app.schemas.agent import AgentChatRequest, AgentChatResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/agent",
    tags=["AI Agent"],
)


@router.post(
    "/chat",
    response_model=AgentChatResponse,
)
def chat_with_agent(
    request: AgentChatRequest,
) -> AgentChatResponse:
    thread_id = request.thread_id or str(uuid4())

    try:
        answer = ask_business_question(
            question=request.question,
            thread_id=thread_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("BizBuddy AI Agent request failed.")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI Agent request failed. Check server logs.",
        ) from exc

    if not answer or not answer.strip():
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI Agent returned an empty response.",
        )

    return AgentChatResponse(
        thread_id=thread_id,
        answer=answer,
    )
