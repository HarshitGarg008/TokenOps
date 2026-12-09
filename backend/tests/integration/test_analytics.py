import uuid
from decimal import Decimal

import pytest
import pytest_asyncio

from app.schemas.usage import UsageCreate
from app.services.analytics_service import analytics_service
from app.services.usage_service import usage_service


@pytest_asyncio.fixture
async def seeded_db(db, organization):
    records = [
        (
            "fast-model",
            "groq/llama-3.1-8b-instant",
            "groq",
            100,
            50,
            "0.001",
            200.0,
        ),
        (
            "smart-model",
            "groq/llama-3.3-70b-versatile",
            "groq",
            200,
            100,
            "0.002",
            400.0,
        ),
        (
            "gemini-model",
            "gemini/gemini-2.5-flash",
            "gemini",
            300,
            150,
            "0.003",
            600.0,
        ),
    ]

    for record in records:
        alias, model, provider, inp, out, cost, latency = record

        usage = UsageCreate(
            request_id=uuid.uuid4(),
            requested_model=alias,
            actual_model=model,
            provider=provider,
            prompt_tokens=inp,
            completion_tokens=out,
            total_tokens=inp + out,
            cost_usd=Decimal(cost),
            latency_ms=latency,
            status="success",
            organization_id=organization.id,
        )

        await usage_service.record_usage(
            db=db,
            usage=usage,
        )

    return db


@pytest.mark.asyncio
async def test_analytics_summary(seeded_db, organization):
    result = await analytics_service.get_summary(
        seeded_db,
        30,
        organization.id,
    )

    assert result.total_requests == 3
    assert result.successful_requests == 3
    assert result.total_prompt_tokens == 600
    assert result.total_completion_tokens == 300
    assert result.total_tokens == 900
    assert result.total_cost_usd == Decimal("0.006")
    assert result.average_latency_ms == 400.0
    assert result.unknown_cost_requests == 0


@pytest.mark.asyncio
async def test_cost_by_model(seeded_db, organization):
    result = await analytics_service.get_cost_by_model(seeded_db, 30, organization.id)

    assert len(result) == 3

    assert result[0].model == "gemini/gemini-2.5-flash"
    assert result[0].total_cost_usd == Decimal("0.003")


@pytest.mark.asyncio
async def test_cost_by_provider(seeded_db, organization):
    result = await analytics_service.get_cost_by_provider(
        seeded_db, 30, organization.id
    )

    providers = {row.provider: row for row in result}

    assert len(providers) == 2
    assert providers["groq"].total_requests == 2
    assert providers["gemini"].total_requests == 1
    assert providers["groq"].total_cost_usd == Decimal("0.003")


@pytest.mark.asyncio
async def test_daily_usage(seeded_db, organization):
    result = await analytics_service.get_daily_usage(seeded_db, 30, organization.id)

    assert sum(row.total_requests for row in result) == 3
    assert sum(row.total_tokens for row in result) == 900


@pytest.mark.asyncio
async def test_token_distribution(seeded_db, organization):
    result = await analytics_service.get_token_distribution(
        seeded_db, 30, organization.id
    )

    assert result.prompt_tokens == 600
    assert result.completion_tokens == 300
    assert result.total_tokens == 900


@pytest.mark.asyncio
async def test_latency(seeded_db, organization):
    result = await analytics_service.get_latency(seeded_db, 30, organization.id)

    assert result.average_latency_ms == 400.0
    assert result.min_latency_ms == 200.0
    assert result.max_latency_ms == 600.0
    assert result.p50_latency_ms == 400.0
    assert result.p95_latency_ms == pytest.approx(580.0)
    assert result.p99_latency_ms == pytest.approx(596.0)


@pytest.mark.asyncio
async def test_empty_database(db, organization):
    result = await analytics_service.get_summary(
        db,
        30,
        organization.id,
    )

    assert result.total_requests == 0
    assert result.total_tokens == 0
    assert result.total_cost_usd == Decimal(0)
    assert result.average_cost_usd is None
    assert result.average_latency_ms == 0


@pytest.mark.asyncio
async def test_unknown_cost(db, organization):
    usage = UsageCreate(
        request_id=uuid.uuid4(),
        organization_id=organization.id,
        requested_model="unknown-model",
        total_tokens=100,
        cost_usd=None,
        latency_ms=200.0,
        status="success",
    )

    await usage_service.record_usage(db=db, usage=usage)

    result = await analytics_service.get_summary(
        db,
        30,
        organization.id,
    )

    assert result.total_requests == 1
    assert result.unknown_cost_requests == 1
    assert result.average_cost_usd is None
