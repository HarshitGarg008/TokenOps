import pytest

from app.agents.state import create_initial_state
from app.agents.supervisor import Supervisor


@pytest.fixture
def supervisor():
    return Supervisor()


class TestSupervisor:
    @pytest.mark.parametrize(
        ("objective", "expected_agent"),
        [
            ("Analyze AI costs", "cost_agent"),
            ("Check monthly budget", "budget_agent"),
            ("Analyze model routing", "routing_agent"),
            ("Detect unusual spikes", "anomaly_agent"),
            ("Retrieve knowledge", "rag_agent"),
            ("Suggest optimization", "optimization_agent"),
            ("Hello there", "general_agent"),
        ],
    )
    def test_agent_selection(
        self,
        supervisor,
        objective,
        expected_agent,
    ):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective=objective,
        )

        assert supervisor.select_agent(state) == expected_agent

    def test_skip_visited_agent(self, supervisor):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs and budget",
        )

        state["visited_agents"] = ["cost_agent"]

        assert supervisor.select_agent(state) == "budget_agent"

    def test_finish_after_all_agents(self, supervisor):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
        )

        state["visited_agents"] = ["cost_agent"]

        assert supervisor.select_agent(state) == "finish"

    def test_step_limit(self, supervisor):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs and budget",
            max_steps=1,
        )

        state["step_count"] = 1

        assert supervisor.select_agent(state) == "finish"

    def test_execute_returns_routing_update(self, supervisor):
        state = create_initial_state(
            organization_id="org-001",
            user_id="user-001",
            objective="Analyze costs",
        )

        result = supervisor.execute(state)

        assert result["current_agent"] == "supervisor"
        assert result["next_agent"] == "cost_agent"
        assert result["status"] == "running"
