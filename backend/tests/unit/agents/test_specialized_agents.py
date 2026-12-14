from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.agents.nodes.anomaly_agent import AnomalyAgent
from app.agents.nodes.budget_agent import BudgetAgent
from app.agents.nodes.cost_agent import CostAgent
from app.agents.nodes.general_agent import GeneralAgent
from app.agents.nodes.optimization_agent import OptimizationAgent
from app.agents.nodes.rag_agent import RAGAgent
from app.agents.nodes.routing_agent import RoutingAgent
from app.agents.state import create_initial_state
from app.agents.tools.anomaly_utils import detect_spikes
from app.schemas.gateway import ChatResponse, TokenUsage


@pytest.fixture(autouse=True)
def deterministic_tool_selection(monkeypatch):
    async def mock_select_tools(
        *,
        state,
        agent_name,
        candidates,
    ):
        return candidates, {}

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.select_tools",
        mock_select_tools,
    )


@pytest.fixture
def state():
    return create_initial_state(
        organization_id=str(uuid4()),
        user_id=str(uuid4()),
        objective="Analyze AI infrastructure",
    )


@pytest.fixture
def llm_response():
    return ChatResponse(
        request_id=str(uuid4()),
        requested_model="smart-model",
        actual_model="test-model",
        content="Test analysis completed.",
        usage=TokenUsage(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        ),
        latency_ms=100,
        estimated_cost_usd=0.001,
        cache_hit=False,
    )


def make_tool_result(
    tool_name,
    *,
    success=True,
    result=None,
):
    return {
        "execution_id": str(uuid4()),
        "tool_name": tool_name,
        "agent_name": "test_agent",
        "success": success,
        "result": result or {},
        "error": None if success else "Tool failed",
        "latency_ms": 10.0,
        "timestamp": "2026-01-01T00:00:00+00:00",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("agent_class", "expected_tools"),
    [
        (CostAgent, 4),
        (BudgetAgent, 1),
        (RoutingAgent, 3),
        (AnomalyAgent, 3),
        (OptimizationAgent, 6),
        (GeneralAgent, 0),
    ],
)
async def test_specialized_agent(
    agent_class,
    expected_tools,
    state,
    llm_response,
    monkeypatch,
):
    agent = agent_class()

    async def mock_tool(**kwargs):
        return make_tool_result(kwargs["tool_name"])

    tool_mock = AsyncMock(side_effect=mock_tool)

    monkeypatch.setattr(
        agent,
        "execute_tool",
        tool_mock,
    )

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.agent_llm.generate",
        AsyncMock(return_value=llm_response),
    )

    result = await agent.aexecute(state)

    assert result["current_agent"] == agent.name
    assert result["next_agent"] == "supervisor"
    assert result["step_count"] == 1
    assert result["visited_agents"] == [agent.name]

    assert tool_mock.await_count == expected_tools

    assert len(result["tool_results"]) == expected_tools

    assert result["total_prompt_tokens"] == 100
    assert result["total_completion_tokens"] == 50
    assert result["total_cost_microusd"] == 1000

    assert result["errors"] == []


@pytest.mark.asyncio
async def test_cache_hit_metrics(
    state,
    llm_response,
    monkeypatch,
):
    response = llm_response.model_copy(
        update={
            "cache_hit": True,
            "estimated_cost_usd": 0,
        }
    )

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.agent_llm.generate",
        AsyncMock(return_value=response),
    )

    result = await GeneralAgent().aexecute(state)

    assert result["total_prompt_tokens"] == 0
    assert result["total_completion_tokens"] == 0
    assert result["total_cost_microusd"] == 0


@pytest.mark.asyncio
async def test_unknown_cost(
    state,
    llm_response,
    monkeypatch,
):
    response = llm_response.model_copy(update={"estimated_cost_usd": None})

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.agent_llm.generate",
        AsyncMock(return_value=response),
    )

    result = await GeneralAgent().aexecute(state)

    assert result["unknown_cost_calls"] == 1
    assert result["total_cost_microusd"] == 0


@pytest.mark.asyncio
async def test_tool_failure(
    state,
    monkeypatch,
):
    agent = BudgetAgent()

    monkeypatch.setattr(
        agent,
        "execute_tool",
        AsyncMock(
            return_value=make_tool_result(
                "get_budget_status",
                success=False,
            )
        ),
    )

    llm_mock = AsyncMock()

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.agent_llm.generate",
        llm_mock,
    )

    result = await agent.aexecute(state)

    assert len(result["errors"]) == 1
    assert len(result["tool_results"]) == 1

    assert result["execution_steps"][0]["status"] == "failed"

    llm_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_llm_failure(
    state,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.agents.nodes.base_agent.agent_llm.generate",
        AsyncMock(side_effect=RuntimeError("Provider unavailable")),
    )

    result = await GeneralAgent().aexecute(state)

    assert len(result["errors"]) == 1

    assert result["execution_steps"][0]["status"] == "failed"


@pytest.mark.asyncio
async def test_rag_agent(
    state,
    monkeypatch,
):
    agent = RAGAgent()

    monkeypatch.setattr(
        agent,
        "execute_tool",
        AsyncMock(
            return_value=make_tool_result(
                "query_knowledge",
                result={
                    "answer": "Monthly budget is $500 [S1].",
                    "sources": [
                        {
                            "source_id": "S1",
                            "filename": "policy.pdf",
                            "page_number": 2,
                        }
                    ],
                    "cited_source_ids": ["S1"],
                    "embedding_tokens": 10,
                    "generation_prompt_tokens": 100,
                    "generation_completion_tokens": 40,
                    "embedding_cost_usd": "0.00001",
                    "generation_cost_usd": "0.001",
                    "total_cost_usd": "0.00101",
                },
            )
        ),
    )

    result = await agent.aexecute(state)

    content = result["messages"][0].content

    assert "[S1]" in content
    assert "policy.pdf" in content

    assert result["total_prompt_tokens"] == 110
    assert result["total_completion_tokens"] == 40
    assert result["total_cost_microusd"] == 1010


def test_anomaly_insufficient_data():
    assert detect_spikes([10, 20, 30]) == []


def test_anomaly_stable_usage():
    assert detect_spikes([10] * 20) == []


def test_anomaly_constant_baseline_spike():
    result = detect_spikes([10] * 10 + [100])

    assert len(result) == 1
    assert result[0]["value"] == 100


def test_anomaly_statistical_spike():
    result = detect_spikes([9, 10, 11, 9, 10, 11, 10, 100])

    assert len(result) == 1
    assert result[0]["z_score"] >= 3
