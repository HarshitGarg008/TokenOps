from operator import add
from typing import Annotated, Literal, NotRequired, TypedDict
from uuid import uuid4

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages

from app.agents.reliability.memory import ConversationTurn

AgentName = Literal[
    "supervisor",
    "cost_agent",
    "budget_agent",
    "routing_agent",
    "anomaly_agent",
    "rag_agent",
    "optimization_agent",
    "general_agent",
    "finish",
]


ExecutionStatus = Literal[
    "pending",
    "running",
    "awaiting_approval",
    "completed",
    "failed",
    "cancelled",
]


class AgentError(TypedDict):
    agent: str
    error_type: str
    message: str
    retryable: bool
    timestamp: str


class ToolExecutionResult(TypedDict):
    execution_id: str
    tool_name: str
    agent_name: str
    success: bool
    result: dict[str, object]
    error: str | None
    latency_ms: float
    timestamp: str
    arguments: NotRequired[dict[str, object]]
    reused: NotRequired[bool]


class AgentExecutionStep(TypedDict):
    step_number: int
    agent_name: str
    action: str
    status: str
    latency_ms: float
    timestamp: str


class RoutingDecision(TypedDict):
    next_agent: AgentName
    reason: str
    task: str
    strategy: Literal["llm", "fallback", "limit"]


class AgentState(TypedDict):
    # ==========================================
    # EXECUTION CONTEXT
    # ==========================================

    run_id: str
    thread_id: str
    status: ExecutionStatus

    # ==========================================
    # TENANT CONTEXT
    # ==========================================

    organization_id: str
    user_id: str
    team_id: str | None

    # ==========================================
    # CONVERSATION CONTEXT
    # ==========================================

    messages: Annotated[
        list[AnyMessage],
        add_messages,
    ]

    objective: str

    # ==========================================
    # AGENT COORDINATION
    # ==========================================

    current_agent: AgentName
    next_agent: AgentName

    visited_agents: Annotated[
        list[str],
        add,
    ]

    agent_task: str

    routing_decisions: Annotated[
        list[RoutingDecision],
        add,
    ]

    execution_plan: NotRequired[list[AgentName]]

    # ==========================================
    # TOOL EXECUTION
    # ==========================================

    tool_results: Annotated[
        list[ToolExecutionResult],
        add,
    ]

    # ==========================================
    # EXECUTION TRACKING
    # ==========================================

    execution_steps: Annotated[
        list[AgentExecutionStep],
        add,
    ]

    errors: Annotated[
        list[AgentError],
        add,
    ]

    # ==========================================
    # EXECUTION LIMITS
    # ==========================================

    step_count: Annotated[int, add]
    max_steps: int

    retry_count: int
    max_retries: int

    # ==========================================
    # FINANCIAL METRICS
    # ==========================================

    total_prompt_tokens: Annotated[int, add]
    total_completion_tokens: Annotated[int, add]

    total_cost_microusd: Annotated[int, add]

    unknown_cost_calls: Annotated[int, add]

    total_node_latency_ms: Annotated[float, add]

    # ==========================================
    # HUMAN-IN-THE-LOOP
    # ==========================================

    requires_approval: bool

    approval_status: Literal[
        "not_required",
        "pending",
        "approved",
        "rejected",
    ]

    pending_action: dict[str, object] | None
    approval_required: NotRequired[bool]
    conversation_history: NotRequired[list[ConversationTurn]]

    # ==========================================
    # FINAL OUTPUT
    # ==========================================

    final_response: str | None


# ==========================================
# INITIAL STATE FACTORY
# ==========================================


def create_initial_state(
    *,
    organization_id: str,
    user_id: str,
    objective: str,
    team_id: str | None = None,
    thread_id: str | None = None,
    max_steps: int = 15,
    max_retries: int = 3,
    approval_required=False,
) -> AgentState:

    objective = objective.strip()

    if not objective:
        raise ValueError("Agent objective cannot be empty")

    if max_steps < 1:
        raise ValueError("max_steps must be greater than zero")

    if max_retries < 0:
        raise ValueError("max_retries cannot be negative")

    return AgentState(
        # Execution context
        run_id=str(uuid4()),
        thread_id=thread_id or str(uuid4()),
        status="pending",
        # Tenant context
        organization_id=organization_id,
        user_id=user_id,
        team_id=team_id,
        # Conversation
        messages=[HumanMessage(content=objective)],
        objective=objective,
        # Agent coordination
        current_agent="supervisor",
        next_agent="supervisor",
        visited_agents=[],
        agent_task=objective,
        routing_decisions=[],
        # Tool execution
        tool_results=[],
        # Execution tracking
        execution_steps=[],
        errors=[],
        # Execution limits
        step_count=0,
        max_steps=max_steps,
        retry_count=0,
        max_retries=max_retries,
        # Financial metrics
        total_prompt_tokens=0,
        total_completion_tokens=0,
        total_cost_microusd=0,
        unknown_cost_calls=0,
        total_node_latency_ms=0.0,
        # Human approval
        requires_approval=False,
        approval_status="not_required",
        pending_action=None,
        # conversation history
        conversation_history=[],
        # Final response
        final_response=None,
        execution_plan=[],
    )
