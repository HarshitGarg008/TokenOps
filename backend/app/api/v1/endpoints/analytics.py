from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.analytics import (
    AnalyticsSummary,
    DailyUsage,
    LatencyAnalytics,
    ModelAnalytics,
    ProviderAnalytics,
    TokenDistribution,
)
from app.services.analytics_service import analytics_service

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]

DaysFilter = Annotated[
    int,
    Query(ge=1, le=365),
]


@router.get(
    "/summary",
    response_model=AnalyticsSummary,
)
async def get_summary(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_summary(db, days)


@router.get(
    "/cost-by-model",
    response_model=list[ModelAnalytics],
)
async def get_cost_by_model(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_cost_by_model(db, days)


@router.get(
    "/cost-by-provider",
    response_model=list[ProviderAnalytics],
)
async def get_cost_by_provider(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_cost_by_provider(db, days)


@router.get(
    "/daily-usage",
    response_model=list[DailyUsage],
)
async def get_daily_usage(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_daily_usage(db, days)


@router.get(
    "/token-distribution",
    response_model=TokenDistribution,
)
async def get_token_distribution(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_token_distribution(db, days)


@router.get(
    "/latency",
    response_model=LatencyAnalytics,
)
async def get_latency(
    db: DatabaseSession,
    days: DaysFilter = 30,
):
    return await analytics_service.get_latency(db, days)
