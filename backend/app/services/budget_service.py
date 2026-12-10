from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organization import Organization
from app.models.usage_log import UsageLog
from app.schemas.budget import BudgetResponse, BudgetUpdate


class BudgetExceededError(Exception):
    pass


class BudgetPricingUnavailableError(Exception):
    pass


class BudgetService:
    WARNING_THRESHOLD = 80

    @staticmethod
    def get_month_bounds(
        now: datetime | None = None,
    ) -> tuple[datetime, datetime]:

        now = now or datetime.now(UTC)

        now = now.astimezone(UTC)

        period_start = now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        if period_start.month == 12:
            period_end = period_start.replace(
                year=period_start.year + 1,
                month=1,
            )

        else:
            period_end = period_start.replace(
                month=period_start.month + 1,
            )

        return period_start, period_end

    async def get_organization(
        self,
        db: AsyncSession,
        organization_id: UUID,
    ) -> Organization:

        statement = select(Organization).where(
            Organization.id == organization_id,
            Organization.is_active.is_(True),
        )

        result = await db.execute(statement)

        organization = result.scalar_one_or_none()

        if organization is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        return organization

    async def get_monthly_spending(
        self,
        db: AsyncSession,
        organization_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> tuple[Decimal, int]:

        statement = select(
            func.coalesce(
                func.sum(UsageLog.cost_usd),
                0,
            ),
            func.count().filter(UsageLog.cost_usd.is_(None)),
        ).where(
            UsageLog.organization_id == organization_id,
            UsageLog.created_at >= period_start,
            UsageLog.created_at < period_end,
            UsageLog.status == "success",
            UsageLog.cache_hit.is_(False),
        )

        result = await db.execute(statement)

        spending, unknown_cost_requests = result.one()

        return (
            Decimal(str(spending)),
            int(unknown_cost_requests),
        )

    async def get_budget(
        self,
        db: AsyncSession,
        organization_id: UUID,
    ) -> BudgetResponse:

        organization = await self.get_organization(
            db=db,
            organization_id=organization_id,
        )

        period_start, period_end = self.get_month_bounds()

        spending, unknown_cost_requests = await self.get_monthly_spending(
            db=db,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
        )

        budget = organization.monthly_budget_usd

        remaining = None
        utilization = None
        warning_triggered = False
        budget_exhausted = False

        if budget is not None and budget > 0:
            remaining = max(
                Decimal(0),
                budget - spending,
            )

            utilization = float((spending / budget) * 100)

            warning_triggered = utilization >= self.WARNING_THRESHOLD

            budget_exhausted = spending >= budget

        return BudgetResponse(
            organization_id=organization.id,
            monthly_budget_usd=budget,
            budget_enabled=organization.budget_enabled,
            current_spending_usd=spending,
            remaining_budget_usd=remaining,
            utilization_percentage=utilization,
            warning_threshold_percentage=(self.WARNING_THRESHOLD),
            warning_triggered=warning_triggered,
            budget_exhausted=budget_exhausted,
            unknown_cost_requests=unknown_cost_requests,
            period_start=period_start,
            period_end=period_end,
        )

    async def update_budget(
        self,
        db: AsyncSession,
        organization_id: UUID,
        payload: BudgetUpdate,
    ) -> BudgetResponse:

        organization = await self.get_organization(
            db=db,
            organization_id=organization_id,
        )

        organization.monthly_budget_usd = payload.monthly_budget_usd

        organization.budget_enabled = payload.budget_enabled

        await db.commit()

        return await self.get_budget(
            db=db,
            organization_id=organization_id,
        )

    async def enforce_budget(
        self,
        db: AsyncSession,
        organization_id: UUID,
    ) -> None:

        organization = await self.get_organization(
            db=db,
            organization_id=organization_id,
        )

        if not organization.budget_enabled:
            return

        budget = organization.monthly_budget_usd

        if budget is None or budget <= 0:
            raise BudgetExceededError("Organization budget is not configured")

        period_start, period_end = self.get_month_bounds()

        spending, unknown_cost_requests = await self.get_monthly_spending(
            db=db,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
        )

        if spending >= budget:
            raise BudgetExceededError("Organization monthly AI budget exhausted")

        if unknown_cost_requests > 0:
            raise BudgetPricingUnavailableError(
                "Budget enforcement cannot verify total "
                "spending because some requests have "
                "unknown costs"
            )


budget_service = BudgetService()
