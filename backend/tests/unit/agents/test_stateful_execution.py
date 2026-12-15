from unittest.mock import AsyncMock

import httpx
import pytest

from app.agents.reliability.locking import thread_lock_key
from app.agents.reliability.memory import (
    MAX_HISTORY_CHARS,
    MAX_HISTORY_TURNS,
    build_conversation_history,
)
from app.agents.reliability.retry import (
    RetryPolicy,
    execute_with_retry,
    is_safe_gateway_retry,
)


def test_thread_lock_key_is_deterministic():
    assert thread_lock_key("thread-1") == thread_lock_key("thread-1")


def test_thread_lock_keys_are_distinct():
    assert thread_lock_key("thread-1") != thread_lock_key("thread-2")


def test_thread_lock_key_signed_bigint():
    key = thread_lock_key("tokenops:test-thread")

    assert -(2**63) <= key < 2**63


def test_conversation_history_preserved():
    history = build_conversation_history(
        {
            "status": "completed",
            "objective": "Analyze costs",
            "final_response": "Total spending is $10",
        }
    )

    assert len(history) == 1
    assert history[0]["objective"] == "Analyze costs"
    assert history[0]["response"] == "Total spending is $10"


def test_cancelled_run_not_added_to_history():
    history = build_conversation_history(
        {
            "status": "cancelled",
            "objective": "Analyze costs",
            "final_response": "Rejected",
        }
    )

    assert history == []


def test_history_turn_limit():
    history = build_conversation_history(
        {
            "status": "completed",
            "objective": "Latest question",
            "final_response": "Latest answer",
            "conversation_history": [
                {
                    "objective": f"Question {i}",
                    "response": f"Answer {i}",
                }
                for i in range(20)
            ],
        }
    )

    assert len(history) == MAX_HISTORY_TURNS
    assert history[-1]["objective"] == "Latest question"


def test_history_character_limit():
    history = build_conversation_history(
        {
            "status": "completed",
            "objective": "Latest question",
            "final_response": "a" * 10000,
            "conversation_history": [
                {
                    "objective": "Question",
                    "response": "b" * 4000,
                }
                for _ in range(20)
            ],
        }
    )

    size = sum(len(turn["objective"]) + len(turn["response"]) for turn in history)

    assert size <= MAX_HISTORY_CHARS


@pytest.mark.asyncio
async def test_safe_gateway_retry_recovers():
    operation = AsyncMock(
        side_effect=[
            httpx.ConnectError("Connection failed"),
            "success",
        ]
    )

    result = await execute_with_retry(
        operation,
        policy=RetryPolicy(
            max_retries=2,
            initial_delay=0.001,
        ),
        classifier=is_safe_gateway_retry,
    )

    assert result == "success"
    assert operation.await_count == 2


@pytest.mark.asyncio
async def test_read_timeout_not_retried():
    operation = AsyncMock(side_effect=httpx.ReadTimeout("Response timed out"))

    with pytest.raises(httpx.ReadTimeout):
        await execute_with_retry(
            operation,
            policy=RetryPolicy(max_retries=3),
            classifier=is_safe_gateway_retry,
        )

    assert operation.await_count == 1


@pytest.mark.asyncio
async def test_zero_retries():
    operation = AsyncMock(side_effect=httpx.ConnectError("Connection failed"))

    with pytest.raises(httpx.ConnectError):
        await execute_with_retry(
            operation,
            policy=RetryPolicy(max_retries=0),
            classifier=is_safe_gateway_retry,
        )

    assert operation.await_count == 1
