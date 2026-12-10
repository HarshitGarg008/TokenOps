from fastapi import APIRouter

from app.api.dependencies import (
    AdminMembership,
    DatabaseSession,
)
from app.schemas.budget import (
    BudgetResponse,
    BudgetUpdate,
)
from app.services.budget_service import budget_service

router = APIRouter(
    prefix="/organizations/{organization_id}/budget",
    tags=["Budgets"],
)


@router.get(
    "",
    response_model=BudgetResponse,
)
async def get_budget(
    db: DatabaseSession,
    membership: AdminMembership,
) -> BudgetResponse:

    return await budget_service.get_budget(
        db=db,
        organization_id=membership.organization_id,
    )


@router.put(
    "",
    response_model=BudgetResponse,
)
async def update_budget(
    payload: BudgetUpdate,
    db: DatabaseSession,
    membership: AdminMembership,
) -> BudgetResponse:

    return await budget_service.update_budget(
        db=db,
        organization_id=membership.organization_id,
        payload=payload,
    )
