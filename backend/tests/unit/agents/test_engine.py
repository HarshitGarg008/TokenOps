import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.messages import AIMessage
from langgraph.errors import GraphRecursionError
from pydantic import ValidationError

from app.agents.engine import AgentExecutionEngine
from app.agents.exceptions import (
    AgentExecutionLimitError,
    AgentWorkflowError,
)
from app.agents.nodes.base_agent import BaseAgent
from app.agents.orchestration import ResponseSynthesizer
from app.agents.schemas import AgentExecutionRequest
from app.agents.supervisor import Supervisor

TEST_ORGANIZATION_ID = "00000000-0000-4000-8000-000000000001"
TEST_USER_ID = "00000000-0000-4000-8000-000000000002"

SECOND_ORGANIZATION_ID = "00000000-0000-4000-8000-000000000003"
SECOND_USER_ID = "00000000-0000-4000-8000-000000000004"

MOCK_PROMPT_TOKENS = 100
MOCK_COMPLETION_TOKENS = 50
MOCK_COST_MICROUSD = 250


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
        "execution_steps": [
            {
                "step_number": state["step_count"] + 1,
                "agent_name": self.name,
                "action": "agent_execution",
                "status": "completed",
                "latency_ms": 10.0,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        ],
        "step_count": 1,
        "total_prompt_tokens": MOCK_PROMPT_TOKENS,
        "total_completion_tokens": MOCK_COMPLETION_TOKENS,
        "total_cost_microusd": MOCK_COST_MICROUSD,
        "unknown_cost_calls": 0,
        "total_node_latency_ms": 10.0,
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
def engine(monkeypatch):
    monkeypatch.setattr(
        BaseAgent,
        "aexecute",
        mock_agent_execute,
    )

    monkeypatch.setattr(Supervisor, "aexecute", mock_supervisor_execute)
    monkeypatch.setattr(ResponseSynthesizer, "finalize", mock_synthesizer_finalize)

    return AgentExecutionEngine()


class TestAgentExecutionEngine:
    def test_sync_execution(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id=TEST_ORGANIZATION_ID,
            user_id=TEST_USER_ID,
        )

        assert response.status == "completed"
        assert response.step_count == 1
        assert response.visited_agents == ["cost_agent"]
        assert response.errors == []

    @pytest.mark.asyncio
    async def test_async_execution(self, engine):
        response = await engine.aexecute(
            AgentExecutionRequest(objective="Analyze budget"),
            organization_id=TEST_ORGANIZATION_ID,
            user_id=TEST_USER_ID,
        )

        assert response.status == "completed"
        assert response.visited_agents == ["budget_agent"]
        assert response.step_count == 1
        assert response.errors == []

    def test_metrics(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id=TEST_ORGANIZATION_ID,
            user_id=TEST_USER_ID,
        )

        assert response.status == "completed"

        assert response.metrics.total_prompt_tokens == MOCK_PROMPT_TOKENS

        assert response.metrics.total_completion_tokens == MOCK_COMPLETION_TOKENS

        assert response.metrics.total_tokens == (
            MOCK_PROMPT_TOKENS + MOCK_COMPLETION_TOKENS
        )

        assert response.metrics.total_cost_microusd == MOCK_COST_MICROUSD

        assert response.metrics.unknown_cost_calls == 0
        assert response.metrics.execution_latency_ms >= 0
        assert response.metrics.total_node_latency_ms == 10.0

    def test_thread_id_preservation(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id=TEST_ORGANIZATION_ID,
            user_id=TEST_USER_ID,
            thread_id="thread-001",
        )

        assert response.thread_id == "thread-001"

    def test_execution_limit(self, engine):
        response = engine.execute(
            AgentExecutionRequest(
                objective="Analyze costs and budget",
                max_steps=1,
            ),
            organization_id=TEST_ORGANIZATION_ID,
            user_id=TEST_USER_ID,
        )

        assert response.step_count == 1
        assert response.max_steps == 1
        assert response.visited_agents == ["cost_agent"]

    def test_invalid_organization(self, engine):
        with pytest.raises(ValueError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="",
                user_id=TEST_USER_ID,
            )

    def test_invalid_user(self, engine):
        with pytest.raises(ValueError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id="",
            )

    def test_workflow_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(side_effect=RuntimeError("Unexpected failure"))

        with pytest.raises(AgentWorkflowError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id=TEST_USER_ID,
            )

        engine.graph.ainvoke.assert_awaited_once()

    def test_recursion_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(
            side_effect=GraphRecursionError("Recursion limit reached")
        )

        with pytest.raises(AgentExecutionLimitError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id=TEST_USER_ID,
            )

        engine.graph.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_async_workflow_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(side_effect=RuntimeError("Unexpected failure"))

        with pytest.raises(AgentWorkflowError):
            await engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id=TEST_USER_ID,
            )

        engine.graph.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_async_recursion_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(
            side_effect=GraphRecursionError("Recursion limit reached")
        )

        with pytest.raises(AgentExecutionLimitError):
            await engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id=TEST_USER_ID,
            )

        engine.graph.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_concurrent_execution_isolation(self, engine):
        first, second = await asyncio.gather(
            engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id=TEST_ORGANIZATION_ID,
                user_id=TEST_USER_ID,
            ),
            engine.aexecute(
                AgentExecutionRequest(objective="Analyze budget"),
                organization_id=SECOND_ORGANIZATION_ID,
                user_id=SECOND_USER_ID,
            ),
        )

        assert first.status == "completed"
        assert second.status == "completed"

        assert first.run_id != second.run_id
        assert first.thread_id != second.thread_id

        assert first.organization_id == TEST_ORGANIZATION_ID
        assert second.organization_id == SECOND_ORGANIZATION_ID

        assert first.visited_agents == ["cost_agent"]
        assert second.visited_agents == ["budget_agent"]

        assert first.step_count == 1
        assert second.step_count == 1

        assert first.metrics.total_tokens == 150
        assert second.metrics.total_tokens == 150

        assert first.metrics.total_cost_microusd == 250
        assert second.metrics.total_cost_microusd == 250

        assert first.errors == []
        assert second.errors == []

    @pytest.mark.parametrize(
        "objective",
        ["", " ", "\n"],
    )
    def test_invalid_objective(self, objective):
        with pytest.raises(ValidationError):
            AgentExecutionRequest(objective=objective)

    @pytest.mark.parametrize(
        "max_steps",
        [0, -1, 51],
    )
    def test_invalid_max_steps(self, max_steps):
        with pytest.raises(ValidationError):
            AgentExecutionRequest(
                objective="Analyze costs",
                max_steps=max_steps,
            )

    @pytest.mark.parametrize(
        "max_retries",
        [-1, 6],
    )
    def test_invalid_max_retries(self, max_retries):
        with pytest.raises(ValidationError):
            AgentExecutionRequest(
                objective="Analyze costs",
                max_retries=max_retries,
            )
