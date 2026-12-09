import uuid
from decimal import Decimal

import pytest

from app.models.organization import Organization
from app.schemas.usage import UsageCreate
from app.services.usage_service import usage_service


@pytest.mark.asyncio
async def test_record_usage(db, organization):
    request_id = uuid.uuid4()

    usage = UsageCreate(
        request_id=request_id,
        organization_id=organization.id,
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
async def test_tenant_isolation(db, organization):
    other_org = Organization(
        name="Other Organization",
        slug=f"other-org-{uuid.uuid4().hex[:8]}",
        is_active=True,
    )

    db.add(other_org)
    await db.commit()
    await db.refresh(other_org)

    first_usage = UsageCreate(
        request_id=uuid.uuid4(),
        organization_id=organization.id,
        requested_model="fast-model",
        total_tokens=100,
        latency_ms=100.0,
        status="success",
    )

    second_usage = UsageCreate(
        request_id=uuid.uuid4(),
        organization_id=other_org.id,
        requested_model="smart-model",
        total_tokens=500,
        latency_ms=200.0,
        status="success",
    )

    await usage_service.record_usage(
        db=db,
        usage=first_usage,
    )

    await usage_service.record_usage(
        db=db,
        usage=second_usage,
    )

    first_logs = await usage_service.get_usage_logs(
        db=db,
        organization_id=organization.id,
    )

    second_logs = await usage_service.get_usage_logs(
        db=db,
        organization_id=other_org.id,
    )

    assert len(first_logs) == 1
    assert len(second_logs) == 1

    assert first_logs[0].organization_id == organization.id
    assert second_logs[0].organization_id == other_org.id

    assert first_logs[0].total_tokens == 100
    assert second_logs[0].total_tokens == 500


@pytest.mark.asyncio
async def test_get_usage_logs(db, organization):
    usage = UsageCreate(
        request_id=uuid.uuid4(),
        organization_id=organization.id,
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
        organization_id=organization.id,
        limit=10,
        offset=0,
    )

    assert len(logs) == 1
    assert logs[0].organization_id == organization.id
    assert logs[0].requested_model == "gemini-model"
    assert logs[0].total_tokens == 300
