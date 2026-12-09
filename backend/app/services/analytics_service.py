from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.analytics_repository import (
    analytics_repository,
)
from app.schemas.analytics import (
    AnalyticsSummary,
    DailyUsage,
    LatencyAnalytics,
    ModelAnalytics,
    ProviderAnalytics,
    TokenDistribution,
)


class AnalyticsService:
    @staticmethod
    def get_start_date(days: int) -> datetime:
        return datetime.now(UTC) - timedelta(days=days)

    async def get_summary(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> AnalyticsSummary:

        result = await analytics_repository.get_summary(
            db,
            self.get_start_date(days),
            organization_id,
        )

        return AnalyticsSummary(**result)

    async def get_cost_by_model(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> list[ModelAnalytics]:

        results = await analytics_repository.get_cost_by_model(
            db,
            self.get_start_date(days),
            organization_id,
        )

        return [ModelAnalytics(**row) for row in results]

    async def get_cost_by_provider(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> list[ProviderAnalytics]:

        results = await analytics_repository.get_cost_by_provider(
            db, self.get_start_date(days), organization_id
        )

        return [ProviderAnalytics(**row) for row in results]

    async def get_daily_usage(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> list[DailyUsage]:

        results = await analytics_repository.get_daily_usage(
            db, self.get_start_date(days), organization_id
        )

        return [DailyUsage(**row) for row in results]

    async def get_token_distribution(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> TokenDistribution:

        summary = await self.get_summary(db, days, organization_id)

        return TokenDistribution(
            prompt_tokens=summary.total_prompt_tokens,
            completion_tokens=summary.total_completion_tokens,
            total_tokens=summary.total_tokens,
        )

    async def get_latency(
        self,
        db: AsyncSession,
        days: int,
        organization_id: UUID,
    ) -> LatencyAnalytics:

        result = await analytics_repository.get_latency(
            db,
            self.get_start_date(days),
            organization_id,
        )

        return LatencyAnalytics(**result)


analytics_service = AnalyticsService()
