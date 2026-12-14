from datetime import UTC, datetime

import pytest
from langchain_core.messages import AIMessage

from app.agents.graph_builder import AgentGraphBuilder
from app.agents.nodes.base_agent import BaseAgent
from app.agents.orchestration import ResponseSynthesizer
from app.agents.supervisor import Supervisor

TEST_ORGANIZATION_ID = "00000000-0000-4000-8000-000000000001"
TEST_USER_ID = "00000000-0000-4000-8000-000000000002"

MOCK_PROMPT_TOKENS = 100
MOCK_COMPLETION_TOKENS = 50
MOCK_COST_MICROUSD = 250
MOCK_LATENCY_MS = 10.0


async def mock_agent_execute(self, state):
    return {
        "current_agent": self.name,
        "next_agent": "supervisor",
        "messages": [
            AIMessage(
                content=f"{self.name}: Analysis completed successfully.",
                name=self.name,
            )
        ],
        "visited_agents": [self.name],
        "tool_results": [],
        "errors": [],
        "execution_steps": [
            {
                "step_number": state["step_count"] + 1,
                "agent_name": self.name,
                "action": "agent_execution",
                "status": "completed",
                "latency_ms": MOCK_LATENCY_MS,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        ],
        "step_count": 1,
        "total_prompt_tokens": MOCK_PROMPT_TOKENS,
        "total_completion_tokens": MOCK_COMPLETION_TOKENS,
        "total_cost_microusd": MOCK_COST_MICROUSD,
        "unknown_cost_calls": 0,
        "total_node_latency_ms": MOCK_LATENCY_MS,
    }


async def mock_supervisor_execute(self, state):
    return self.execute(state)


async def mock_synthesizer_finalize(self, state):
    final_response = self.fallback(state)

    if state["errors"]:
        final_response += "\n\nSome execution steps encountered errors."

    if state["step_count"] >= state["max_steps"]:
        final_response += "\n\nExecution step limit reached."

    all_failed = bool(state["execution_steps"]) and all(
        step["status"] == "failed" for step in state["execution_steps"]
    )

    return {
        "current_agent": "finish",
        "next_agent": "finish",
        "status": "failed" if all_failed else "completed",
        "final_response": final_response,
        "messages": [AIMessage(content=final_response, name="finish")],
    }


@pytest.fixture
def graph(monkeypatch):
    monkeypatch.setattr(
        BaseAgent,
        "aexecute",
        mock_agent_execute,
    )

    monkeypatch.setattr(Supervisor, "aexecute", mock_supervisor_execute)
    monkeypatch.setattr(ResponseSynthesizer, "finalize", mock_synthesizer_finalize)

    return AgentGraphBuilder().build()


def build_input(objective, **kwargs):
    return {
        "objective": objective,
        "organization_id": TEST_ORGANIZATION_ID,
        "user_id": TEST_USER_ID,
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

    @pytest.mark.asyncio
    async def test_automatic_initialization(self, graph):
        result = await graph.ainvoke(build_input("Analyze costs"))

        assert result["run_id"]
        assert result["thread_id"]
        assert result["max_steps"] == 15
        assert result["max_retries"] == 3
        assert result["status"] == "completed"
        assert result["organization_id"] == TEST_ORGANIZATION_ID
        assert result["user_id"] == TEST_USER_ID

    @pytest.mark.asyncio
    async def test_single_agent_execution(self, graph):
        result = await graph.ainvoke(build_input("Analyze costs"))

        assert result["visited_agents"] == ["cost_agent"]
        assert result["step_count"] == 1
        assert result["status"] == "completed"
        assert result["errors"] == []

    @pytest.mark.asyncio
    async def test_multi_agent_execution(self, graph):
        result = await graph.ainvoke(
            build_input("Analyze costs, budget and optimization")
        )

        assert result["visited_agents"] == [
            "cost_agent",
            "budget_agent",
            "optimization_agent",
        ]

        assert result["step_count"] == 3
        assert result["status"] == "completed"
        assert result["errors"] == []

    @pytest.mark.asyncio
    async def test_general_agent_fallback(self, graph):
        result = await graph.ainvoke(build_input("Hello there"))

        assert result["visited_agents"] == ["general_agent"]
        assert result["step_count"] == 1
        assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_execution_limit(self, graph):
        result = await graph.ainvoke(
            build_input(
                "Analyze costs, budget and model routing",
                max_steps=2,
            )
        )

        assert result["step_count"] == 2
        assert len(result["visited_agents"]) == 2

        assert result["visited_agents"] == [
            "cost_agent",
            "budget_agent",
        ]

        assert "Execution step limit reached" in result["final_response"]

    @pytest.mark.asyncio
    async def test_execution_history(self, graph):
        result = await graph.ainvoke(build_input("Analyze costs and budget"))

        steps = result["execution_steps"]

        assert len(steps) == 2

        assert steps[0]["step_number"] == 1
        assert steps[1]["step_number"] == 2

        assert steps[0]["agent_name"] == "cost_agent"
        assert steps[1]["agent_name"] == "budget_agent"

        assert steps[0]["status"] == "completed"
        assert steps[1]["status"] == "completed"

        assert steps[0]["latency_ms"] == MOCK_LATENCY_MS
        assert steps[1]["latency_ms"] == MOCK_LATENCY_MS

    @pytest.mark.asyncio
    async def test_final_response(self, graph):
        result = await graph.ainvoke(build_input("Analyze costs"))

        assert result["final_response"]
        assert "cost_agent" in result["final_response"]
        assert result["current_agent"] == "finish"
        assert result["next_agent"] == "finish"
        assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_llm_cost_tracking(self, graph):
        result = await graph.ainvoke(build_input("Analyze costs"))

        assert result["status"] == "completed"

        assert result["total_prompt_tokens"] == MOCK_PROMPT_TOKENS

        assert result["total_completion_tokens"] == MOCK_COMPLETION_TOKENS

        assert result["total_cost_microusd"] == MOCK_COST_MICROUSD

        assert result["total_node_latency_ms"] == MOCK_LATENCY_MS

        assert result["unknown_cost_calls"] == 0

    @pytest.mark.asyncio
    async def test_multi_agent_cost_aggregation(self, graph):
        result = await graph.ainvoke(
            build_input("Analyze costs, budget and optimization")
        )

        assert result["status"] == "completed"
        assert result["step_count"] == 3

        assert result["total_prompt_tokens"] == MOCK_PROMPT_TOKENS * 3

        assert result["total_completion_tokens"] == MOCK_COMPLETION_TOKENS * 3

        assert result["total_cost_microusd"] == MOCK_COST_MICROUSD * 3

        assert result["total_node_latency_ms"] == MOCK_LATENCY_MS * 3

        assert result["unknown_cost_calls"] == 0
        assert result["errors"] == []

    @pytest.mark.asyncio
    async def test_independent_runs(self, graph):
        first = await graph.ainvoke(build_input("Analyze costs"))

        second = await graph.ainvoke(build_input("Analyze budget"))

        assert first["run_id"] != second["run_id"]
        assert first["thread_id"] != second["thread_id"]

        assert first["visited_agents"] == ["cost_agent"]
        assert second["visited_agents"] == ["budget_agent"]

        assert first["step_count"] == 1
        assert second["step_count"] == 1

        assert first["total_cost_microusd"] == MOCK_COST_MICROUSD

        assert second["total_cost_microusd"] == MOCK_COST_MICROUSD

        assert first["status"] == "completed"
        assert second["status"] == "completed"

        assert first["errors"] == []
        assert second["errors"] == []

    @pytest.mark.asyncio
    async def test_missing_organization(self, graph):
        with pytest.raises(
            ValueError,
            match="organization_id",
        ):
            await graph.ainvoke(
                {
                    "objective": "Analyze costs",
                    "user_id": TEST_USER_ID,
                }
            )

    @pytest.mark.asyncio
    async def test_missing_user(self, graph):
        with pytest.raises(
            ValueError,
            match="user_id",
        ):
            await graph.ainvoke(
                {
                    "objective": "Analyze costs",
                    "organization_id": TEST_ORGANIZATION_ID,
                }
            )
