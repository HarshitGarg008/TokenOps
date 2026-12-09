import uuid
from decimal import Decimal

import pytest

from app.schemas.usage import UsageCreate
from app.services.usage_service import usage_service


@pytest.mark.asyncio
async def test_record_usage(db):
    request_id = uuid.uuid4()

    usage = UsageCreate(
        request_id=request_id,
        requested_model="fast-model",
        actual_model="groq/llama-3.1-8b-instant",
        provider="groq",
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150,
        cost_usd=Decimal("0.0000100000"),
        latency_ms=250.5,
        status="success",
    )

    result = await usage_service.record_usage(
        db=db,
        usage=usage,
    )

    assert result.id is not None
    assert result.request_id == request_id
    assert result.total_tokens == 150
    assert result.cost_usd == Decimal("0.0000100000")
    assert result.status == "success"


@pytest.mark.asyncio
async def test_get_usage_logs(db):
    usage = UsageCreate(
        request_id=uuid.uuid4(),
        requested_model="gemini-model",
        actual_model="gemini/gemini-2.5-flash",
        provider="gemini",
        prompt_tokens=200,
        completion_tokens=100,
        total_tokens=300,
        cost_usd=Decimal("0.0001000000"),
        latency_ms=500.0,
        status="success",
    )

    await usage_service.record_usage(
        db=db,
        usage=usage,
    )

    logs = await usage_service.get_usage_logs(
        db=db,
        limit=10,
        offset=0,
    )

    assert len(logs) == 1
    assert logs[0].provider == "gemini"
    assert logs[0].total_tokens == 300
