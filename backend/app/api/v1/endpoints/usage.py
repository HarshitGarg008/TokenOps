## This endpoint supports pagination so we don't load thousands of database records in a single request.
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import (
    AdminMembership,
    DatabaseSession,
)
from app.schemas.usage import UsageResponse
from app.services.usage_service import usage_service

router = APIRouter(
    prefix="/usage",
    tags=["Usage Tracking"],
)


@router.get(
    "/logs",
    response_model=list[UsageResponse],
)
async def get_usage_logs(
    db: DatabaseSession,
    membership: AdminMembership,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await usage_service.get_usage_logs(
        db=db,
        organization_id=membership.organization_id,
        limit=limit,
        offset=offset,
    )
