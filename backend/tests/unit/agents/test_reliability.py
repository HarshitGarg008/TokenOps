from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agents.graph_builder import AgentGraphBuilder
from app.agents.reliability.identity import (
    checkpoint_thread_id,
)
from app.agents.reliability.retry import (
    RetryPolicy,
    execute_with_retry,
    is_retryable,
)


@pytest.mark.asyncio
async def test_retry_recovers(monkeypatch):
    monkeypatch.setattr(
        "app.agents.reliability.retry.asyncio.sleep",
        AsyncMock(),
    )

    operation = AsyncMock(
        side_effect=[
            httpx.ConnectError("Unavailable"),
            httpx.ConnectError("Unavailable"),
            "success",
        ]
    )

    result = await execute_with_retry(
        operation,
        policy=RetryPolicy(max_retries=3),
    )

    assert result == "success"
    assert operation.await_count == 3


@pytest.mark.asyncio
async def test_retry_limit(monkeypatch):
    monkeypatch.setattr(
        "app.agents.reliability.retry.asyncio.sleep",
        AsyncMock(),
    )

    operation = AsyncMock(side_effect=httpx.ConnectError("Unavailable"))

    with pytest.raises(httpx.ConnectError):
        await execute_with_retry(
            operation,
            policy=RetryPolicy(max_retries=2),
        )

    assert operation.await_count == 3


@pytest.mark.asyncio
async def test_permanent_failure_not_retried():
    operation = AsyncMock(side_effect=ValueError("Invalid input"))

    with pytest.raises(ValueError):
        await execute_with_retry(
            operation,
            policy=RetryPolicy(),
        )

    assert operation.await_count == 1


def test_retry_classification():
    assert is_retryable(httpx.ConnectError("Unavailable"))

    assert not is_retryable(ValueError("Invalid arguments"))

    assert not is_retryable(httpx.ReadTimeout("Unknown outcome"))


def test_invalid_retry_policy():
    with pytest.raises(ValueError):
        RetryPolicy(max_retries=10)


def test_tenant_checkpoint_isolation():
    user_id = str(uuid4())
    thread_id = str(uuid4())

    first = checkpoint_thread_id(
        organization_id=str(uuid4()),
        user_id=user_id,
        thread_id=thread_id,
    )

    second = checkpoint_thread_id(
        organization_id=str(uuid4()),
        user_id=user_id,
        thread_id=thread_id,
    )

    assert first != second


def test_user_checkpoint_isolation():
    organization_id = str(uuid4())
    thread_id = str(uuid4())

    first = checkpoint_thread_id(
        organization_id=organization_id,
        user_id=str(uuid4()),
        thread_id=thread_id,
    )

    second = checkpoint_thread_id(
        organization_id=organization_id,
        user_id=str(uuid4()),
        thread_id=thread_id,
    )

    assert first != second


@pytest.fixture
def approval_graph():
    return AgentGraphBuilder().build(
        checkpointer=InMemorySaver(),
    )


@pytest.fixture
def approval_input():
    return {
        "objective": "Analyze AI expenditure",
        "organization_id": str(uuid4()),
        "user_id": str(uuid4()),
        "thread_id": str(uuid4()),
        "approval_required": True,
        "max_steps": 7,
        "max_retries": 3,
    }


@pytest.mark.asyncio
async def test_workflow_interrupt(
    approval_graph,
    approval_input,
):
    config = {
        "configurable": {
            "thread_id": approval_input["thread_id"],
        }
    }

    result = await approval_graph.ainvoke(
        approval_input,
        config=config,
    )

    assert result["status"] == "awaiting_approval"
    assert result["approval_status"] == "pending"
    assert result["requires_approval"] is True
    assert result["step_count"] == 0
    assert result["total_cost_microusd"] == 0


@pytest.mark.asyncio
async def test_reject_workflow(
    approval_graph,
    approval_input,
):
    config = {
        "configurable": {
            "thread_id": approval_input["thread_id"],
        }
    }

    await approval_graph.ainvoke(
        approval_input,
        config=config,
    )

    result = await approval_graph.ainvoke(
        Command(
            resume={"decision": "reject"},
        ),
        config=config,
    )

    assert result["status"] == "cancelled"
    assert result["approval_status"] == "rejected"
    assert result["requires_approval"] is False
    assert result["step_count"] == 0
    assert result["total_cost_microusd"] == 0
    assert result["visited_agents"] == []


@pytest.mark.asyncio
async def test_checkpoint_preserves_run_id(
    approval_graph,
    approval_input,
):
    config = {
        "configurable": {
            "thread_id": approval_input["thread_id"],
        }
    }

    initial = await approval_graph.ainvoke(
        approval_input,
        config=config,
    )

    snapshot = await approval_graph.aget_state(
        config,
    )

    assert snapshot.values["run_id"] == initial["run_id"]

    resumed = await approval_graph.ainvoke(
        Command(
            resume={"decision": "reject"},
        ),
        config=config,
    )

    assert resumed["run_id"] == initial["run_id"]
