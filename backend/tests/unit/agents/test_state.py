import pytest
from langchain_core.messages import HumanMessage

from app.agents.state import create_initial_state


class TestAgentState:
    def test_initial_state(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze AI expenditure",
        )

        assert state["organization_id"] == "org-001"
        assert state["user_id"] == "user-001"
        assert state["status"] == "pending"
        assert state["current_agent"] == "supervisor"
        assert state["next_agent"] == "supervisor"
        assert state["step_count"] == 0

    def test_initial_message(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze token usage",
        )

        assert len(state["messages"]) == 1

        assert isinstance(
            state["messages"][0],
            HumanMessage,
        )

        assert state["messages"][0].content == "Analyze token usage"

    def test_unique_run_ids(self):
        params = {
            "organization_id": "org-001",
            "user_id": "user-001",
            "objective": "Analyze costs",
        }

        first = create_initial_state(**params)
        second = create_initial_state(**params)

        assert first["run_id"] != second["run_id"]

    def test_thread_id_preservation(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
            thread_id="thread-001",
        )

        assert state["thread_id"] == "thread-001"

    def test_execution_limits(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
            max_steps=10,
            max_retries=2,
        )

        assert state["max_steps"] == 10
        assert state["max_retries"] == 2

    def test_financial_metrics_initialized(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
        )

        assert state["total_prompt_tokens"] == 0
        assert state["total_completion_tokens"] == 0
        assert state["total_cost_microusd"] == 0
        assert state["unknown_cost_calls"] == 0
        assert state["total_node_latency_ms"] == 0.0

    def test_approval_initialized(self):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
        )

        assert state["requires_approval"] is False
        assert state["approval_status"] == "not_required"
        assert state["pending_action"] is None

    def test_state_isolation(self):
        params = {
            "organization_id": "org-001",
            "user_id": "user-001",
            "objective": "Analyze costs",
        }

        first = create_initial_state(**params)
        second = create_initial_state(**params)

        first["visited_agents"].append("cost_agent")

        assert second["visited_agents"] == []

    @pytest.mark.parametrize(
        "objective",
        ["", " ", "\n"],
    )
    def test_empty_objective(self, objective):
        with pytest.raises(ValueError):
            create_initial_state(
                organization_id="org-001",
                user_id="user-001",
                objective=objective,
            )

    def test_invalid_max_steps(self):
        with pytest.raises(ValueError):
            create_initial_state(
                organization_id="org-001",
                user_id="user-001",
                objective="Analyze costs",
                max_steps=0,
            )

    def test_invalid_max_retries(self):
        with pytest.raises(ValueError):
            create_initial_state(
                organization_id="org-001",
                user_id="user-001",
                objective="Analyze costs",
                max_retries=-1,
            )
