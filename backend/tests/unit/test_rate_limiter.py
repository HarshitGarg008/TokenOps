from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.rate_limiter import (
    RateLimiterUnavailableError,
    rate_limiter,
)
from app.core.redis import redis_client


@pytest.fixture(autouse=True)
def configure_rate_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RATE_LIMIT_ENABLED",
        True,
    )

    monkeypatch.setattr(
        settings,
        "RATE_LIMIT_REQUESTS",
        5,
    )

    monkeypatch.setattr(
        settings,
        "RATE_LIMIT_WINDOW_SECONDS",
        60,
    )


def test_same_api_key_generates_same_redis_key():

    api_key_id = uuid4()

    assert rate_limiter.generate_key(api_key_id) == rate_limiter.generate_key(
        api_key_id
    )


def test_different_api_keys_are_isolated():

    assert rate_limiter.generate_key(uuid4()) != rate_limiter.generate_key(uuid4())


@pytest.mark.asyncio
async def test_first_request_allowed(monkeypatch):

    monkeypatch.setattr(
        redis_client,
        "eval",
        AsyncMock(return_value=[1, 60]),
    )

    result = await rate_limiter.check(uuid4())

    assert result.allowed is True
    assert result.limit == 5
    assert result.remaining == 4
    assert result.retry_after == 60


@pytest.mark.asyncio
async def test_request_at_limit_allowed(monkeypatch):

    monkeypatch.setattr(
        redis_client,
        "eval",
        AsyncMock(return_value=[5, 30]),
    )

    result = await rate_limiter.check(uuid4())

    assert result.allowed is True
    assert result.remaining == 0


@pytest.mark.asyncio
async def test_request_above_limit_rejected(monkeypatch):

    monkeypatch.setattr(
        redis_client,
        "eval",
        AsyncMock(return_value=[6, 25]),
    )

    result = await rate_limiter.check(uuid4())

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after == 25


@pytest.mark.asyncio
async def test_disabled_rate_limiter(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RATE_LIMIT_ENABLED",
        False,
    )

    mock_eval = AsyncMock()

    monkeypatch.setattr(
        redis_client,
        "eval",
        mock_eval,
    )

    result = await rate_limiter.check(uuid4())

    assert result.allowed is True

    mock_eval.assert_not_awaited()


@pytest.mark.asyncio
async def test_redis_failure(monkeypatch):

    monkeypatch.setattr(
        redis_client,
        "eval",
        AsyncMock(side_effect=RedisError("Redis unavailable")),
    )

    with pytest.raises(RateLimiterUnavailableError):
        await rate_limiter.check(uuid4())


@pytest.mark.asyncio
async def test_retry_after_is_positive(monkeypatch):

    monkeypatch.setattr(
        redis_client,
        "eval",
        AsyncMock(return_value=[6, 0]),
    )

    result = await rate_limiter.check(uuid4())

    assert result.retry_after == 1
