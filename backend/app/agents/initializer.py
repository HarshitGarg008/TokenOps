from app.agents.schemas import (
    AgentExecutionRequest,
    AgentInput,
)
from app.agents.state import (
    AgentState,
    create_initial_state,
)


class AgentInitializer:
    def execute(self, state: AgentInput) -> AgentState:
        request = AgentExecutionRequest(
            objective=state.get("objective", ""),
            max_steps=state.get("max_steps", 15),
            max_retries=state.get("max_retries", 3),
        )

        organization_id = state.get("organization_id")
        user_id = state.get("user_id")

        if not organization_id:
            raise ValueError("organization_id is required")

        if not user_id:
            raise ValueError("user_id is required")

        initial_state = create_initial_state(
            organization_id=organization_id,
            user_id=user_id,
            objective=request.objective,
            team_id=state.get("team_id"),
            thread_id=state.get("thread_id"),
            max_steps=request.max_steps,
            max_retries=request.max_retries,
        )

        initial_state["status"] = "running"
        initial_state["approval_required"] = state.get(
            "approval_required",
            False,
        )
        initial_state["conversation_history"] = state.get(
            "conversation_history",
            [],
        )

        return initial_state
