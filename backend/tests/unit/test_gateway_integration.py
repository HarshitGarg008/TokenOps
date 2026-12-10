from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.gateway.cache import gateway_cache
from app.gateway.client import gateway_client
from app.schemas.gateway import ChatRequest, ChatResponse, TokenUsage
from app.services.budget_service import (
    BudgetExceededError,
    budget_service,
)
from app.services.gateway_service import gateway_service
from app.services.usage_service import usage_service


@pytest.fixture
def organization_id():
    return uuid4()


@pytest.fixture
def request_data():
    return ChatRequest(
        model="auto",
        messages=[
            {
                "role": "user",
                "content": "What is Redis?",
            }
        ],
        temperature=0,
        max_tokens=256,
    )


@pytest.fixture
def provider_response():
    return {
        "model": "groq/llama-3.1-8b-instant",
        "choices": [{"message": {"content": "Redis is an in-memory data store."}}],
        "usage": {
            "prompt_tokens": 20,
            "completion_tokens": 30,
            "total_tokens": 50,
        },
    }


@pytest.fixture
def cached_response():
    return ChatResponse(
        request_id=str(uuid4()),
        requested_model="fast-model",
        selected_model="fast-model",
        actual_model="groq/llama-3.1-8b-instant",
        routing_reason="explicit_model_selection",
        content="Redis is an in-memory data store.",
        usage=TokenUsage(
            prompt_tokens=20,
            completion_tokens=30,
            total_tokens=50,
        ),
        latency_ms=500,
        estimated_cost_usd=0.001,
        cache_hit=False,
    )


@pytest.fixture(autouse=True)
def mock_dependencies(monkeypatch):

    monkeypatch.setattr(
        gateway_cache,
        "is_cacheable",
        lambda request: request.temperature == 0,
    )

    monkeypatch.setattr(
        gateway_cache,
        "get",
        AsyncMock(return_value=None),
    )

    monkeypatch.setattr(
        gateway_cache,
        "set",
        AsyncMock(),
    )

    monkeypatch.setattr(
        budget_service,
        "enforce_budget",
        AsyncMock(),
    )

    monkeypatch.setattr(
        usage_service,
        "record_usage",
        AsyncMock(),
    )

    monkeypatch.setattr(
        "app.services.gateway_service.calculate_cost",
        lambda response: Decimal("0.001"),
    )

    monkeypatch.setattr(
        "app.services.gateway_service.resolve_model",
        lambda model: model,
    )

    monkeypatch.setattr(
        "app.core.config.settings.AUTO_ROUTING_ENABLED",
        True,
    )


@pytest.mark.asyncio
async def test_cache_hit_skips_provider(
    monkeypatch,
    request_data,
    cached_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_cache,
        "get",
        AsyncMock(return_value=cached_response),
    )

    provider_mock = AsyncMock()

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        provider_mock,
    )

    response = await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    assert response.cache_hit is True
    assert response.estimated_cost_usd == 0
    assert response.request_id != cached_response.request_id

    provider_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_cache_hit_bypasses_budget(
    monkeypatch,
    request_data,
    cached_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_cache,
        "get",
        AsyncMock(return_value=cached_response),
    )

    budget_mock = AsyncMock(side_effect=BudgetExceededError("Budget exhausted"))

    monkeypatch.setattr(
        budget_service,
        "enforce_budget",
        budget_mock,
    )

    response = await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    assert response.cache_hit is True

    budget_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_exhausted_budget_blocks_provider(
    monkeypatch,
    request_data,
    organization_id,
):

    monkeypatch.setattr(
        budget_service,
        "enforce_budget",
        AsyncMock(side_effect=BudgetExceededError("Budget exhausted")),
    )

    provider_mock = AsyncMock()

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        provider_mock,
    )

    with pytest.raises(BudgetExceededError):
        await gateway_service.chat(
            request=request_data,
            db=AsyncMock(),
            organization_id=organization_id,
        )

    provider_mock.assert_not_awaited()

    gateway_cache.set.assert_not_awaited()


@pytest.mark.asyncio
async def test_auto_routing_before_provider(
    monkeypatch,
    request_data,
    provider_response,
    organization_id,
):

    provider_mock = AsyncMock(return_value=provider_response)

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        provider_mock,
    )

    response = await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    assert response.requested_model == "auto"
    assert response.selected_model == "fast-model"

    payload = provider_mock.await_args.args[0]

    assert payload["model"] == "fast-model"

    assert request_data.model == "auto"


@pytest.mark.asyncio
async def test_cache_miss_stores_response(
    monkeypatch,
    request_data,
    provider_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        AsyncMock(return_value=provider_response),
    )

    response = await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    assert response.cache_hit is False

    budget_service.enforce_budget.assert_awaited_once()

    gateway_cache.set.assert_awaited_once()


@pytest.mark.asyncio
async def test_cached_usage_has_zero_inference_cost(
    monkeypatch,
    request_data,
    cached_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_cache,
        "get",
        AsyncMock(return_value=cached_response),
    )

    await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    usage = usage_service.record_usage.await_args.kwargs["usage"]

    assert usage.cache_hit is True
    assert usage.cost_usd == 0
    assert usage.total_tokens == 0
    assert usage.prompt_tokens == 0
    assert usage.completion_tokens == 0

    assert usage.organization_id == organization_id


@pytest.mark.asyncio
async def test_provider_usage_preserves_routing(
    monkeypatch,
    request_data,
    provider_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        AsyncMock(return_value=provider_response),
    )

    await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    usage = usage_service.record_usage.await_args.kwargs["usage"]

    assert usage.requested_model == "auto"
    assert usage.selected_model == "fast-model"
    assert usage.routing_reason == "simple_request"
    assert usage.cache_hit is False
    assert usage.total_tokens == 50
    assert usage.cost_usd == Decimal("0.001")


@pytest.mark.asyncio
async def test_nonzero_temperature_bypasses_cache(
    monkeypatch,
    request_data,
    provider_response,
    organization_id,
):

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        AsyncMock(return_value=provider_response),
    )

    request_data = request_data.model_copy(update={"temperature": 0.7})

    await gateway_service.chat(
        request=request_data,
        db=AsyncMock(),
        organization_id=organization_id,
    )

    gateway_cache.get.assert_not_awaited()
    gateway_cache.set.assert_not_awaited()

    budget_service.enforce_budget.assert_awaited_once()


@pytest.mark.asyncio
async def test_provider_failure_not_cached(
    monkeypatch,
    request_data,
    organization_id,
):

    monkeypatch.setattr(
        gateway_client,
        "chat_completion",
        AsyncMock(side_effect=RuntimeError("Provider unavailable")),
    )

    with pytest.raises(RuntimeError):
        await gateway_service.chat(
            request=request_data,
            db=AsyncMock(),
            organization_id=organization_id,
        )

    gateway_cache.set.assert_not_awaited()

    usage_service.record_usage.assert_not_awaited()
