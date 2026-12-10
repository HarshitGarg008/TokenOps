from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    model: str = "fast-model"

    messages: list[Message] = Field(min_length=1)

    temperature: float = Field(
        default=0.7,
        ge=0,
        le=2,
    )

    max_tokens: int = Field(
        default=512,
        ge=1,
        le=4096,
    )


class TokenUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    request_id: str
    requested_model: str
    actual_model: str
    content: str
    usage: TokenUsage
    latency_ms: float
    estimated_cost_usd: float | None = None

    cache_hit: bool = False

    selected_model: str | None = None

    routing_reason: str | None = None
