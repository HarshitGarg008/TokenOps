from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.usage_log import UsageLog
from app.services.budget_service import budget_service


@pytest.mark.asyncio
async def test_monthly_spending_aggregation(
    db,
    organization,
):

    start, end = budget_service.get_month_bounds()

    def make_log(
        cost,
        created_at,
        cache_hit=False,
        status="success",
    ):

        return UsageLog(
            request_id=uuid4(),
            organization_id=organization.id,
            requested_model="fast-model",
            actual_model="groq/test-model",
            provider="groq",
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
            cost_usd=cost,
            latency_ms=100,
            status=status,
            cache_hit=cache_hit,
            created_at=created_at,
        )

    records = [
        # Current month successful inference
        make_log(
            Decimal("2.50"),
            start,
        ),
        make_log(
            Decimal("3.50"),
            start + timedelta(hours=1),
        ),
        # Previous month: excluded
        make_log(
            Decimal("50.00"),
            start - timedelta(seconds=1),
        ),
        # Next month: excluded
        make_log(
            Decimal("50.00"),
            end,
        ),
        # Cached request: excluded
        make_log(
            Decimal(0),
            start,
            cache_hit=True,
        ),
        # Failed request: excluded
        make_log(
            Decimal("10.00"),
            start,
            status="failed",
        ),
        # Unknown pricing
        make_log(
            None,
            start,
        ),
    ]

    db.add_all(records)

    await db.commit()

    spending, unknown = await budget_service.get_monthly_spending(
        db=db,
        organization_id=organization.id,
        period_start=start,
        period_end=end,
    )

    assert spending == Decimal("6.00")
    assert unknown == 1


@pytest.mark.asyncio
async def test_empty_organization_budget(
    db,
    organization,
):

    result = await budget_service.get_budget(
        db=db,
        organization_id=organization.id,
    )

    assert result.current_spending_usd == Decimal(0)
    assert result.unknown_cost_requests == 0
    assert result.budget_enabled is False
    assert result.budget_exhausted is False
