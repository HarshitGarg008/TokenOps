from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import (
    AdminMembership,
    CurrentUser,
    DatabaseSession,
)
from app.evaluations.schemas import (
    EvaluationRunListResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
)
from app.services.evaluation_service import evaluation_service

router = APIRouter(
    prefix="/organizations/{organization_id}/evaluations",
    tags=["Evaluations"],
)


@router.post(
    "/run",
    response_model=EvaluationRunResponse,
    status_code=status.HTTP_201_CREATED,
)
async def run_evaluation(
    organization_id: UUID,
    payload: EvaluationRunRequest,
    db: DatabaseSession,
    user: CurrentUser,
    membership: AdminMembership,
):
    return await evaluation_service.execute(
        db,
        organization_id=membership.organization_id,
        user_id=user.id,
        request=payload,
    )


@router.get(
    "",
    response_model=EvaluationRunListResponse,
)
async def list_evaluations(
    organization_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return await evaluation_service.list_runs(
        db,
        organization_id=membership.organization_id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{run_id}",
    response_model=EvaluationRunResponse,
)
async def get_evaluation(
    organization_id: UUID,
    run_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):
    result = await evaluation_service.get_run(
        db,
        organization_id=membership.organization_id,
        run_id=run_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation run not found",
        )

    return result
