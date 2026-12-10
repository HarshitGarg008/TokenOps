from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.budget import BudgetUpdate
from app.services.budget_service import (
    BudgetExceededError,
    BudgetPricingUnavailableError,
    budget_service,
)


def test_month_bounds():

    now = datetime(
        2026,
        12,
        10,
        12,
        30,
        tzinfo=UTC,
    )

    start, end = budget_service.get_month_bounds(now)

    assert start == datetime(
        2026,
        12,
        1,
        tzinfo=UTC,
    )

    assert end == datetime(
        2027,
        1,
        1,
        tzinfo=UTC,
    )


def test_normal_month_bounds():

    now = datetime(
        2026,
        6,
        15,
        tzinfo=UTC,
    )

    start, end = budget_service.get_month_bounds(now)

    assert start.month == 6
    assert end.month == 7


def test_valid_budget():

    budget = BudgetUpdate(
        monthly_budget_usd=Decimal(100),
        budget_enabled=True,
    )

    assert budget.monthly_budget_usd == Decimal(100)


def test_negative_budget_rejected():

    with pytest.raises(ValidationError):
        BudgetUpdate(
            monthly_budget_usd=Decimal(-100),
            budget_enabled=True,
        )


def test_zero_budget_rejected():

    with pytest.raises(ValidationError):
        BudgetUpdate(
            monthly_budget_usd=Decimal(0),
            budget_enabled=True,
        )


def test_enabled_budget_requires_amount():

    with pytest.raises(ValidationError):
        BudgetUpdate(
            monthly_budget_usd=None,
            budget_enabled=True,
        )


def test_disabled_budget_without_amount():

    budget = BudgetUpdate(
        monthly_budget_usd=None,
        budget_enabled=False,
    )

    assert budget.budget_enabled is False


@pytest.fixture
def mock_organization(monkeypatch):

    organization = SimpleNamespace(
        id=uuid4(),
        budget_enabled=True,
        monthly_budget_usd=Decimal(100),
    )

    monkeypatch.setattr(
        budget_service,
        "get_organization",
        AsyncMock(return_value=organization),
    )

    return organization


@pytest.mark.asyncio
async def test_budget_disabled(
    monkeypatch,
    mock_organization,
):

    mock_organization.budget_enabled = False

    spending_mock = AsyncMock()

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        spending_mock,
    )

    await budget_service.enforce_budget(
        db=AsyncMock(),
        organization_id=mock_organization.id,
    )

    spending_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_request_within_budget(
    monkeypatch,
    mock_organization,
):

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        AsyncMock(return_value=(Decimal(50), 0)),
    )

    await budget_service.enforce_budget(
        db=AsyncMock(),
        organization_id=mock_organization.id,
    )


@pytest.mark.asyncio
async def test_budget_exhausted(
    monkeypatch,
    mock_organization,
):

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        AsyncMock(return_value=(Decimal(100), 0)),
    )

    with pytest.raises(BudgetExceededError):
        await budget_service.enforce_budget(
            db=AsyncMock(),
            organization_id=mock_organization.id,
        )


@pytest.mark.asyncio
async def test_budget_exceeded(
    monkeypatch,
    mock_organization,
):

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        AsyncMock(return_value=(Decimal(120), 0)),
    )

    with pytest.raises(BudgetExceededError):
        await budget_service.enforce_budget(
            db=AsyncMock(),
            organization_id=mock_organization.id,
        )


@pytest.mark.asyncio
async def test_unknown_cost_blocks_inference(
    monkeypatch,
    mock_organization,
):

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        AsyncMock(return_value=(Decimal(20), 1)),
    )

    with pytest.raises(BudgetPricingUnavailableError):
        await budget_service.enforce_budget(
            db=AsyncMock(),
            organization_id=mock_organization.id,
        )


@pytest.mark.asyncio
async def test_warning_threshold(
    monkeypatch,
    mock_organization,
):

    monkeypatch.setattr(
        budget_service,
        "get_monthly_spending",
        AsyncMock(return_value=(Decimal(85), 0)),
    )

    result = await budget_service.get_budget(
        db=AsyncMock(),
        organization_id=mock_organization.id,
    )

    assert result.warning_triggered is True
    assert result.budget_exhausted is False
    assert result.utilization_percentage == 85.0
    assert result.remaining_budget_usd == Decimal(15)
