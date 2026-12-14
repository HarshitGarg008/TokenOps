import pytest

from app.agents.graph_builder import AgentGraphBuilder


@pytest.fixture
def graph():
    return AgentGraphBuilder().build()


def build_input(objective, **kwargs):
    return {
        "objective": objective,
        "organization_id": "org-001",
        "user_id": "user-001",
        **kwargs,
    }


class TestAgentGraph:
    def test_graph_compilation(self, graph):
        nodes = graph.get_graph().nodes

        expected_nodes = {
            "initialize",
            "supervisor",
            "cost_agent",
            "budget_agent",
            "routing_agent",
            "anomaly_agent",
            "rag_agent",
            "optimization_agent",
            "general_agent",
            "finish",
        }

        assert expected_nodes.issubset(nodes)

    def test_automatic_initialization(self, graph):
        result = graph.invoke(build_input("Analyze costs"))

        assert result["run_id"]
        assert result["thread_id"]
        assert result["max_steps"] == 15
        assert result["max_retries"] == 3
        assert result["status"] == "completed"

    def test_single_agent_execution(self, graph):
        result = graph.invoke(build_input("Analyze costs"))

        assert result["visited_agents"] == ["cost_agent"]
        assert result["step_count"] == 1

    def test_multi_agent_execution(self, graph):
        result = graph.invoke(build_input("Analyze costs, budget and optimization"))

        assert result["visited_agents"] == [
            "cost_agent",
            "budget_agent",
            "optimization_agent",
        ]

        assert result["step_count"] == 3
        assert result["status"] == "completed"

    def test_general_agent_fallback(self, graph):
        result = graph.invoke(build_input("Hello there"))

        assert result["visited_agents"] == ["general_agent"]

    def test_execution_limit(self, graph):
        result = graph.invoke(
            build_input(
                "Analyze costs, budget and model routing",
                max_steps=2,
            )
        )

        assert result["step_count"] == 2
        assert len(result["visited_agents"]) == 2

        assert "Execution step limit reached" in result["final_response"]

    def test_execution_history(self, graph):
        result = graph.invoke(build_input("Analyze costs and budget"))

        steps = result["execution_steps"]

        assert len(steps) == 2
        assert steps[0]["step_number"] == 1
        assert steps[1]["step_number"] == 2

        assert steps[0]["agent_name"] == "cost_agent"
        assert steps[1]["agent_name"] == "budget_agent"

    def test_final_response(self, graph):
        result = graph.invoke(build_input("Analyze costs"))

        assert result["final_response"]
        assert "cost_agent" in result["final_response"]
        assert result["current_agent"] == "finish"
        assert result["next_agent"] == "finish"

    def test_zero_llm_cost(self, graph):
        result = graph.invoke(build_input("Analyze costs"))

        assert result["total_prompt_tokens"] == 0
        assert result["total_completion_tokens"] == 0
        assert result["total_cost_microusd"] == 0

    def test_independent_runs(self, graph):
        first = graph.invoke(build_input("Analyze costs"))

        second = graph.invoke(build_input("Analyze budget"))

        assert first["run_id"] != second["run_id"]

        assert first["visited_agents"] == ["cost_agent"]

        assert second["visited_agents"] == ["budget_agent"]

    def test_missing_organization(self, graph):
        with pytest.raises(
            ValueError,
            match="organization_id",
        ):
            graph.invoke(
                {
                    "objective": "Analyze costs",
                    "user_id": "user-001",
                }
            )

    def test_missing_user(self, graph):
        with pytest.raises(
            ValueError,
            match="user_id",
        ):
            graph.invoke(
                {
                    "objective": "Analyze costs",
                    "organization_id": "org-001",
                }
            )
