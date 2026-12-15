import json
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage

from app.agents.nodes.cost_agent import CostAgent
from app.agents.orchestration import (
    ResponseSynthesizer,
    select_tools,
)
from app.agents.state import create_initial_state
from app.agents.supervisor import Supervisor
from app.agents.tools import register_default_tools
from app.schemas.gateway import ChatResponse, TokenUsage


@pytest.fixture
def state():
    register_default_tools()

    return create_initial_state(
        organization_id=str(uuid4()),
        user_id=str(uuid4()),
        objective="Analyze costs and budget",
    )


def make_response(
    content,
    *,
    cache_hit=False,
    cost=0.001,
):
    return ChatResponse(
        request_id=str(uuid4()),
        requested_model="smart-model",
        actual_model="test-model",
        content=content,
        usage=TokenUsage(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        ),
        latency_ms=100,
        estimated_cost_usd=cost,
        cache_hit=cache_hit,
    )


def mock_llm(monkeypatch, response):
    mock = AsyncMock(return_value=response)

    monkeypatch.setattr(
        "app.agents.llm.agent_llm.complete",
        mock,
    )

    return mock


@pytest.mark.asyncio
async def test_intelligent_routing(state, monkeypatch):
    llm = mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "agents": ["budget_agent"],
                    "reason": "Budget utilization is relevant",
                }
            )
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "budget_agent"

    assert result["execution_plan"] == ["budget_agent"]

    assert result["routing_decisions"][0]["strategy"] == "llm"

    llm.assert_awaited_once()


@pytest.mark.asyncio
async def test_invalid_json_fallback(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response("Invalid JSON"),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "cost_agent"
    assert result["routing_decisions"][0]["strategy"] == "fallback"

    # Invalid model output still incurs cost.
    assert result["total_cost_microusd"] == 1000


@pytest.mark.asyncio
async def test_provider_failure_fallback(state, monkeypatch):
    monkeypatch.setattr(
        "app.agents.llm.agent_llm.complete",
        AsyncMock(side_effect=RuntimeError("Unavailable")),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "cost_agent"
    assert result["routing_decisions"][0]["strategy"] == "fallback"


@pytest.mark.asyncio
async def test_duplicate_agent_prevention(state, monkeypatch):
    state["visited_agents"] = ["cost_agent"]
    state["step_count"] = 1

    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "next_agent": "cost_agent",
                    "reason": "Repeat analysis",
                    "task": "Analyze costs again",
                }
            )
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "budget_agent"
    assert result["routing_decisions"][0]["strategy"] == "fallback"


@pytest.mark.asyncio
async def test_premature_finish(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "next_agent": "finish",
                    "reason": "Stop",
                    "task": "",
                }
            )
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "cost_agent"


@pytest.mark.asyncio
async def test_execution_limit_without_llm(state, monkeypatch):
    state["step_count"] = state["max_steps"]

    llm = mock_llm(
        monkeypatch,
        make_response("{}"),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "finish"
    llm.assert_not_awaited()


@pytest.mark.asyncio
async def test_execution_plan_does_not_expand_with_findings(
    state,
    monkeypatch,
):
    state["execution_plan"] = ["cost_agent"]
    state["visited_agents"] = ["cost_agent"]
    state["step_count"] = 1

    state["messages"].append(
        AIMessage(
            content="Spending increased unexpectedly.",
            name="cost_agent",
        )
    )

    llm = mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "agents": ["anomaly_agent"],
                    "reason": "Investigate unexpected spending",
                }
            )
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "finish"
    assert result["execution_plan"] == ["cost_agent"]

    assert result["routing_decisions"][0]["reason"] == (
        "All planned agents have executed"
    )

    llm.assert_not_awaited()


@pytest.mark.asyncio
async def test_cached_supervisor_metrics(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "next_agent": "cost_agent",
                    "reason": "Cost analysis",
                    "task": "Analyze costs",
                }
            ),
            cache_hit=True,
            cost=0,
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["total_prompt_tokens"] == 0
    assert result["total_completion_tokens"] == 0
    assert result["total_cost_microusd"] == 0


@pytest.mark.asyncio
async def test_unknown_supervisor_cost(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "next_agent": "cost_agent",
                    "reason": "Cost analysis",
                    "task": "Analyze costs",
                }
            ),
            cost=None,
        ),
    )

    result = await Supervisor().aexecute(state)

    assert result["unknown_cost_calls"] == 1
    assert result["total_cost_microusd"] == 0


@pytest.mark.asyncio
async def test_intelligent_tool_selection(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "tool_names": ["get_usage_summary"],
                }
            )
        ),
    )

    selected, metrics = await select_tools(
        state=state,
        agent_name="cost_agent",
        candidates=(
            ("get_usage_summary", {"days": 30}),
            ("get_cost_by_model", {"days": 30}),
        ),
    )

    assert selected == (("get_usage_summary", {"days": 30}),)

    assert metrics["total_cost_microusd"] == 1000


@pytest.mark.asyncio
async def test_invalid_tool_selection(state, monkeypatch):
    mock_llm(
        monkeypatch,
        make_response(
            json.dumps(
                {
                    "tool_names": ["query_knowledge"],
                }
            )
        ),
    )

    candidates = (
        ("get_usage_summary", {"days": 30}),
        ("get_cost_by_model", {"days": 30}),
    )

    selected, _ = await select_tools(
        state=state,
        agent_name="cost_agent",
        candidates=candidates,
    )

    assert selected == candidates


@pytest.mark.asyncio
async def test_tool_result_reuse(state, monkeypatch):
    state["tool_results"] = [
        {
            "execution_id": str(uuid4()),
            "tool_name": "get_usage_summary",
            "agent_name": "optimization_agent",
            "success": True,
            "result": {"total_requests": 100},
            "error": None,
            "latency_ms": 10,
            "timestamp": "2026-01-01T00:00:00+00:00",
            "arguments": {"days": 30},
            "reused": False,
        }
    ]

    executor = AsyncMock()

    monkeypatch.setattr(
        "app.agents.nodes.base_agent.tool_executor.execute",
        executor,
    )

    result = await CostAgent().execute_tool(
        state=state,
        tool_name="get_usage_summary",
        arguments={"days": 30},
    )

    assert result["reused"] is True
    assert result["agent_name"] == "cost_agent"
    assert result["result"]["total_requests"] == 100

    executor.assert_not_awaited()


@pytest.mark.asyncio
async def test_synthesis(state, monkeypatch):
    state["visited_agents"] = [
        "cost_agent",
        "budget_agent",
    ]

    state["messages"].extend(
        [
            AIMessage(
                content="Total spending is $10.",
                name="cost_agent",
            ),
            AIMessage(
                content="Monthly budget is $100.",
                name="budget_agent",
            ),
        ]
    )

    mock_llm(
        monkeypatch,
        make_response("Spending is $10 against a $100 monthly budget."),
    )

    result = await ResponseSynthesizer().finalize(state)

    assert result["status"] == "completed"
    assert "$10" in result["final_response"]
    assert "$100" in result["final_response"]
    assert result["total_cost_microusd"] == 1000


@pytest.mark.asyncio
async def test_synthesis_failure_fallback(state, monkeypatch):
    state["visited_agents"] = [
        "cost_agent",
        "budget_agent",
    ]

    state["messages"].extend(
        [
            AIMessage(
                content="Cost findings",
                name="cost_agent",
            ),
            AIMessage(
                content="Budget findings",
                name="budget_agent",
            ),
        ]
    )

    monkeypatch.setattr(
        "app.agents.llm.agent_llm.complete",
        AsyncMock(side_effect=RuntimeError("Unavailable")),
    )

    result = await ResponseSynthesizer().finalize(state)

    assert "Cost findings" in result["final_response"]
    assert "Budget findings" in result["final_response"]


@pytest.mark.asyncio
async def test_continue_multi_agent_plan(
    state,
    monkeypatch,
):
    state["execution_plan"] = [
        "cost_agent",
        "budget_agent",
        "optimization_agent",
    ]

    state["visited_agents"] = ["cost_agent"]
    state["step_count"] = 1

    llm = mock_llm(
        monkeypatch,
        make_response("{}"),
    )

    result = await Supervisor().aexecute(state)

    assert result["next_agent"] == "budget_agent"

    assert result["execution_plan"] == [
        "cost_agent",
        "budget_agent",
        "optimization_agent",
    ]

    llm.assert_not_awaited()


def test_execution_plan_initialized_empty(state):
    assert state["execution_plan"] == []
