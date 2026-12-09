## P50 represents median latency, while P95 and P99 help identify slow requests.
## These metrics will also be useful for our future anomaly detection agent.
from datetime import datetime
from uuid import UUID

from sqlalchemy import Date, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usage_log import UsageLog


class AnalyticsRepository:
    async def get_summary(
        self,
        db: AsyncSession,
        since: datetime,
        organization_id: UUID,
    ):
        query = select(
            func.count(UsageLog.id).label("total_requests"),
            func.count(UsageLog.id)
            .filter(UsageLog.status == "success")
            .label("successful_requests"),
            func.count(UsageLog.id)
            .filter(UsageLog.status == "failed")
            .label("failed_requests"),
            func.coalesce(func.sum(UsageLog.prompt_tokens), 0).label(
                "total_prompt_tokens"
            ),
            func.coalesce(func.sum(UsageLog.completion_tokens), 0).label(
                "total_completion_tokens"
            ),
            func.coalesce(func.sum(UsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(UsageLog.cost_usd), 0).label("total_cost_usd"),
            func.avg(UsageLog.cost_usd).label("average_cost_usd"),
            func.coalesce(func.avg(UsageLog.latency_ms), 0).label("average_latency_ms"),
            func.count(UsageLog.id)
            .filter(UsageLog.cost_usd.is_(None))
            .label("unknown_cost_requests"),
        ).where(
            UsageLog.created_at >= since,
            UsageLog.organization_id == organization_id,
        )

        result = await db.execute(query)

        return result.mappings().one()

    async def get_cost_by_model(
        self,
        db: AsyncSession,
        since: datetime,
        organization_id: UUID,
    ):
        model = func.coalesce(
            UsageLog.actual_model,
            UsageLog.requested_model,
        )

        query = (
            select(
                model.label("model"),
                func.count(UsageLog.id).label("total_requests"),
                func.coalesce(func.sum(UsageLog.prompt_tokens), 0).label(
                    "total_prompt_tokens"
                ),
                func.coalesce(func.sum(UsageLog.completion_tokens), 0).label(
                    "total_completion_tokens"
                ),
                func.coalesce(func.sum(UsageLog.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(UsageLog.cost_usd), 0).label("total_cost_usd"),
                func.coalesce(func.avg(UsageLog.latency_ms), 0).label(
                    "average_latency_ms"
                ),
                func.count(UsageLog.id)
                .filter(UsageLog.cost_usd.is_(None))
                .label("unknown_cost_requests"),
            )
            .where(
                UsageLog.created_at >= since,
                UsageLog.organization_id == organization_id,
            )
            .group_by(model)
            .order_by(func.sum(UsageLog.cost_usd).desc().nulls_last())
        )

        result = await db.execute(query)

        return result.mappings().all()

    async def get_cost_by_provider(
        self,
        db: AsyncSession,
        since: datetime,
        organization_id: UUID,
    ):
        provider = func.coalesce(
            UsageLog.provider,
            "unknown",
        )

        query = (
            select(
                provider.label("provider"),
                func.count(UsageLog.id).label("total_requests"),
                func.coalesce(func.sum(UsageLog.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(UsageLog.cost_usd), 0).label("total_cost_usd"),
                func.count(UsageLog.id)
                .filter(UsageLog.cost_usd.is_(None))
                .label("unknown_cost_requests"),
            )
            .where(
                UsageLog.created_at >= since,
                UsageLog.organization_id == organization_id,
            )
            .group_by(provider)
            .order_by(func.sum(UsageLog.cost_usd).desc().nulls_last())
        )

        result = await db.execute(query)

        return result.mappings().all()

    async def get_daily_usage(
        self,
        db: AsyncSession,
        since: datetime,
        organization_id: UUID,
    ):
        day = cast(
            func.timezone("UTC", UsageLog.created_at),
            Date,
        )

        query = (
            select(
                day.label("date"),
                func.count(UsageLog.id).label("total_requests"),
                func.coalesce(func.sum(UsageLog.prompt_tokens), 0).label(
                    "total_prompt_tokens"
                ),
                func.coalesce(func.sum(UsageLog.completion_tokens), 0).label(
                    "total_completion_tokens"
                ),
                func.coalesce(func.sum(UsageLog.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(UsageLog.cost_usd), 0).label("total_cost_usd"),
                func.count(UsageLog.id)
                .filter(UsageLog.cost_usd.is_(None))
                .label("unknown_cost_requests"),
            )
            .where(
                UsageLog.created_at >= since,
                UsageLog.organization_id == organization_id,
            )
            .group_by(day)
            .order_by(day)
        )

        result = await db.execute(query)

        return result.mappings().all()

    async def get_latency(
        self,
        db: AsyncSession,
        since: datetime,
        organization_id: UUID,
    ):
        query = select(
            func.coalesce(func.avg(UsageLog.latency_ms), 0).label("average_latency_ms"),
            func.coalesce(func.min(UsageLog.latency_ms), 0).label("min_latency_ms"),
            func.coalesce(func.max(UsageLog.latency_ms), 0).label("max_latency_ms"),
            func.coalesce(
                func.percentile_cont(0.50).within_group(UsageLog.latency_ms), 0
            ).label("p50_latency_ms"),
            func.coalesce(
                func.percentile_cont(0.95).within_group(UsageLog.latency_ms), 0
            ).label("p95_latency_ms"),
            func.coalesce(
                func.percentile_cont(0.99).within_group(UsageLog.latency_ms), 0
            ).label("p99_latency_ms"),
        ).where(
            UsageLog.created_at >= since,
            UsageLog.status == "success",
            UsageLog.organization_id == organization_id,
        )

        result = await db.execute(query)

        return result.mappings().one()


analytics_repository = AnalyticsRepository()
