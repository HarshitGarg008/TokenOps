from typing import Literal, NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.agents.reliability.memory import ConversationTurn
from app.agents.state import (
    AgentError,
    AgentExecutionStep,
    ExecutionStatus,
    RoutingDecision,
)


class AgentInput(TypedDict):
    objective: str
    organization_id: str
    user_id: str

    team_id: NotRequired[str | None]
    thread_id: NotRequired[str | None]
    max_steps: NotRequired[int]
    max_retries: NotRequired[int]
    approval_required: NotRequired[bool]
    conversation_history: NotRequired[list[ConversationTurn]]


class AgentExecutionRequest(BaseModel):
    objective: str = Field(
        min_length=1,
        max_length=10000,
    )

    approval_required: bool = False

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


class AgentToolSummary(BaseModel):
    tool_name: str
    agent_name: str
    success: bool
    reused: bool = False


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

    routing_decisions: list[RoutingDecision] = Field(default_factory=list)

    approval_status: str = "not_required"

    pending_action: dict[str, object] | None = None

    tool_executions: list[AgentToolSummary] = Field(default_factory=list)


class SupervisorDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    next_agent: Literal[
        "cost_agent",
        "budget_agent",
        "routing_agent",
        "anomaly_agent",
        "rag_agent",
        "optimization_agent",
        "general_agent",
        "finish",
    ]

    reason: str = Field(min_length=1, max_length=1000)

    task: str = Field(default="", max_length=2000)


class ToolSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_names: list[str] = Field(max_length=10)


class AgentExecutionPlan(BaseModel):
    agents: list[
        Literal[
            "cost_agent",
            "budget_agent",
            "routing_agent",
            "anomaly_agent",
            "rag_agent",
            "optimization_agent",
            "general_agent",
        ]
    ] = Field(min_length=1, max_length=7)

    reason: str = Field(
        min_length=1,
        max_length=1000,
    )
