from pydantic import BaseModel, ConfigDict, Field


class AgentChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(
        min_length=1,
        max_length=5000,
        description="Natural language business question.",
    )

    thread_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        description="Conversation ID for persistent memory.",
    )


class AgentChatResponse(BaseModel):
    thread_id: str
    answer: str
