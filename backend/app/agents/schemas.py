from typing import NotRequired, TypedDict

from pydantic import BaseModel, Field, field_validator

from app.agents.state import (
    AgentError,
    AgentExecutionStep,
    ExecutionStatus,
)


class AgentInput(TypedDict):
    objective: str
    organization_id: str
    user_id: str

    team_id: NotRequired[str | None]
    thread_id: NotRequired[str | None]
    max_steps: NotRequired[int]
    max_retries: NotRequired[int]


class AgentExecutionRequest(BaseModel):
    objective: str = Field(
        min_length=1,
        max_length=10000,
    )

    max_steps: int = Field(
        default=15,
        ge=1,
        le=50,
    )

    max_retries: int = Field(
        default=3,
        ge=0,
        le=5,
    )

    @field_validator("objective")
    @classmethod
    def validate_objective(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Agent objective cannot be empty")

        return value


class AgentExecutionMetrics(BaseModel):
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0

    total_cost_microusd: int = 0
    unknown_cost_calls: int = 0

    total_node_latency_ms: float = 0.0
    execution_latency_ms: float = 0.0


class AgentExecutionResponse(BaseModel):
    run_id: str
    thread_id: str

    organization_id: str

    status: ExecutionStatus

    objective: str
    final_response: str | None

    visited_agents: list[str]

    step_count: int
    max_steps: int

    metrics: AgentExecutionMetrics

    execution_steps: list[AgentExecutionStep]
    errors: list[AgentError]

    requires_approval: bool
