import asyncio
import json
import logging
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware.request_context import (
    RequestContextMiddleware,
)
from app.observability.instrumentation import (
    observe,
    record_gateway_response,
)
from app.observability.logging import (
    JSONFormatter,
    request_id_context,
)
from app.observability.metrics import (
    LLM_COST,
    LLM_REQUESTS,
    LLM_TOKENS,
    LLM_UNKNOWN_COST,
    OPERATION_TOTAL,
)


def counter_value(counter):
    return counter._value.get()


@pytest.fixture
def client():
    app = FastAPI()

    app.add_middleware(RequestContextMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"request_id": request_id_context.get()}

    return TestClient(app)


def test_request_id_generated(client):
    response = client.get("/test")

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id)
    assert response.json()["request_id"] == request_id


def test_existing_request_id_preserved(client):
    request_id = str(uuid4())

    response = client.get(
        "/test",
        headers={"X-Request-ID": request_id},
    )

    assert response.headers["X-Request-ID"] == request_id


def test_invalid_request_id_replaced(client):
    response = client.get(
        "/test",
        headers={"X-Request-ID": "invalid"},
    )

    assert UUID(response.headers["X-Request-ID"])


def test_request_context_reset(client):
    client.get("/test")

    assert request_id_context.get() == "-"


def test_json_logging():
    record = logging.LogRecord(
        name="tokenops.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )

    result = json.loads(JSONFormatter().format(record))

    assert result["level"] == "INFO"
    assert result["message"] == "Test message"
    assert "timestamp" in result
    assert "trace_id" in result
    assert "span_id" in result


def test_logging_request_correlation():
    request_id = str(uuid4())

    token = request_id_context.set(request_id)

    try:
        record = logging.LogRecord(
            name="tokenops.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Correlated message",
            args=(),
            exc_info=None,
        )

        result = json.loads(JSONFormatter().format(record))

        assert result["request_id"] == request_id

    finally:
        request_id_context.reset(token)


@pytest.mark.asyncio
async def test_observe_success():
    counter = OPERATION_TOTAL.labels(
        operation="test.success",
        status="success",
    )

    before = counter_value(counter)

    @observe("test.success")
    async def operation():
        return "completed"

    assert await operation() == "completed"

    assert counter_value(counter) == before + 1


@pytest.mark.asyncio
async def test_observe_failure():
    counter = OPERATION_TOTAL.labels(
        operation="test.failure",
        status="error",
    )

    before = counter_value(counter)

    @observe("test.failure")
    async def operation():
        raise RuntimeError("Failure")

    with pytest.raises(RuntimeError):
        await operation()

    assert counter_value(counter) == before + 1


@pytest.mark.asyncio
async def test_observe_cancellation():
    counter = OPERATION_TOTAL.labels(
        operation="test.cancelled",
        status="cancelled",
    )

    before = counter_value(counter)

    @observe("test.cancelled")
    async def operation():
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        await operation()

    assert counter_value(counter) == before + 1


def make_gateway_response(
    cache_hit=False,
    cost=0.002,
):
    return SimpleNamespace(
        cache_hit=cache_hit,
        estimated_cost_usd=cost,
        usage=SimpleNamespace(
            prompt_tokens=100,
            completion_tokens=50,
        ),
    )


def test_gateway_request_counter():
    counter = LLM_REQUESTS.labels(cache_hit="false")

    before = counter_value(counter)

    record_gateway_response(make_gateway_response())

    assert counter_value(counter) == before + 1


def test_gateway_token_tracking():
    prompt = LLM_TOKENS.labels(token_type="prompt")

    completion = LLM_TOKENS.labels(token_type="completion")

    prompt_before = counter_value(prompt)
    completion_before = counter_value(completion)

    record_gateway_response(make_gateway_response())

    assert counter_value(prompt) == prompt_before + 100

    assert counter_value(completion) == completion_before + 50


def test_gateway_cost_tracking():
    before = counter_value(LLM_COST)

    record_gateway_response(make_gateway_response(cost=0.002))

    assert counter_value(LLM_COST) == pytest.approx(before + 0.002)


def test_cached_response_does_not_count_tokens():
    prompt = LLM_TOKENS.labels(token_type="prompt")

    before = counter_value(prompt)

    record_gateway_response(make_gateway_response(cache_hit=True))

    assert counter_value(prompt) == before


def test_cached_response_does_not_count_cost():
    before = counter_value(LLM_COST)

    record_gateway_response(make_gateway_response(cache_hit=True))

    assert counter_value(LLM_COST) == before


def test_cache_hit_counter():
    counter = LLM_REQUESTS.labels(cache_hit="true")

    before = counter_value(counter)

    record_gateway_response(make_gateway_response(cache_hit=True))

    assert counter_value(counter) == before + 1


def test_unknown_cost_counter():
    before = counter_value(LLM_UNKNOWN_COST)

    record_gateway_response(make_gateway_response(cost=None))

    assert counter_value(LLM_UNKNOWN_COST) == before + 1
