import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.errors import GraphRecursionError
from pydantic import ValidationError

from app.agents.engine import AgentExecutionEngine
from app.agents.exceptions import (
    AgentExecutionLimitError,
    AgentWorkflowError,
)
from app.agents.schemas import AgentExecutionRequest


@pytest.fixture
def engine():
    return AgentExecutionEngine()


class TestAgentExecutionEngine:
    def test_sync_execution(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id="org-001",
            user_id="user-001",
        )

        assert response.status == "completed"
        assert response.step_count == 1
        assert response.visited_agents == ["cost_agent"]

    @pytest.mark.asyncio
    async def test_async_execution(self, engine):
        response = await engine.aexecute(
            AgentExecutionRequest(objective="Analyze budget"),
            organization_id="org-001",
            user_id="user-001",
        )

        assert response.status == "completed"
        assert response.visited_agents == ["budget_agent"]

    def test_metrics(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id="org-001",
            user_id="user-001",
        )

        assert response.metrics.total_tokens == 0
        assert response.metrics.total_cost_microusd == 0
        assert response.metrics.execution_latency_ms >= 0
        assert response.metrics.total_node_latency_ms >= 0

    def test_thread_id_preservation(self, engine):
        response = engine.execute(
            AgentExecutionRequest(objective="Analyze costs"),
            organization_id="org-001",
            user_id="user-001",
            thread_id="thread-001",
        )

        assert response.thread_id == "thread-001"

    def test_execution_limit(self, engine):
        response = engine.execute(
            AgentExecutionRequest(
                objective="Analyze costs and budget",
                max_steps=1,
            ),
            organization_id="org-001",
            user_id="user-001",
        )

        assert response.step_count == 1
        assert response.max_steps == 1

    def test_invalid_organization(self, engine):
        with pytest.raises(ValueError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="",
                user_id="user-001",
            )

    def test_invalid_user(self, engine):
        with pytest.raises(ValueError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="",
            )

    def test_workflow_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.invoke.side_effect = RuntimeError("Unexpected failure")

        with pytest.raises(AgentWorkflowError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="user-001",
            )

    def test_recursion_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.invoke.side_effect = GraphRecursionError("Recursion limit reached")

        with pytest.raises(AgentExecutionLimitError):
            engine.execute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="user-001",
            )

    @pytest.mark.asyncio
    async def test_async_workflow_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(side_effect=RuntimeError("Unexpected failure"))

        with pytest.raises(AgentWorkflowError):
            await engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="user-001",
            )

    @pytest.mark.asyncio
    async def test_async_recursion_exception(self, engine):
        engine.graph = MagicMock()

        engine.graph.ainvoke = AsyncMock(
            side_effect=GraphRecursionError("Recursion limit reached")
        )

        with pytest.raises(AgentExecutionLimitError):
            await engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="user-001",
            )

    @pytest.mark.asyncio
    async def test_concurrent_execution_isolation(self, engine):
        first, second = await asyncio.gather(
            engine.aexecute(
                AgentExecutionRequest(objective="Analyze costs"),
                organization_id="org-001",
                user_id="user-001",
            ),
            engine.aexecute(
                AgentExecutionRequest(objective="Analyze budget"),
                organization_id="org-002",
                user_id="user-002",
            ),
        )

        assert first.run_id != second.run_id

        assert first.organization_id == "org-001"
        assert second.organization_id == "org-002"

        assert first.visited_agents == ["cost_agent"]
        assert second.visited_agents == ["budget_agent"]

        assert first.step_count == 1
        assert second.step_count == 1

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
