from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import (
    CurrentMembership,
    CurrentUser,
    DatabaseSession,
    require_roles,
)
from app.core.permissions import OrganizationRole
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.team import Team
from app.models.user import User
from app.schemas.team import TeamCreate, TeamResponse

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
)

AdminMembership = Annotated[
    OrganizationMember,
    Depends(
        require_roles(
            OrganizationRole.OWNER,
            OrganizationRole.ADMIN,
        )
    ),
]


@router.get("")
async def list_organizations(
    db: DatabaseSession,
    user: CurrentUser,
):
    stmt = (
        select(Organization, OrganizationMember.role)
        .join(
            OrganizationMember,
            Organization.id == OrganizationMember.organization_id,
        )
        .where(
            OrganizationMember.user_id == user.id,
            Organization.is_active.is_(True),
        )
    )

    result = await db.execute(stmt)

    return [
        {
            "id": organization.id,
            "name": organization.name,
            "slug": organization.slug,
            "role": role,
        }
        for organization, role in result.all()
    ]


@router.get("/{organization_id}/membership")
async def get_membership(
    membership: CurrentMembership,
):
    return {
        "organization_id": membership.organization_id,
        "user_id": membership.user_id,
        "role": membership.role,
    }


@router.get("/{organization_id}/members")
async def list_members(
    organization_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):
    stmt = (
        select(User, OrganizationMember.role)
        .join(
            OrganizationMember,
            User.id == OrganizationMember.user_id,
        )
        .where(OrganizationMember.organization_id == organization_id)
    )

    result = await db.execute(stmt)

    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": role,
            "is_active": user.is_active,
        }
        for user, role in result.all()
    ]


@router.get(
    "/{organization_id}/teams",
    response_model=list[TeamResponse],
)
async def list_teams(
    organization_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):
    stmt = (
        select(Team)
        .where(
            Team.organization_id == organization_id,
            Team.is_active.is_(True),
        )
        .order_by(Team.created_at.desc())
    )

    result = await db.execute(stmt)

    return result.scalars().all()


@router.post(
    "/{organization_id}/teams",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_team(
    organization_id: UUID,
    payload: TeamCreate,
    db: DatabaseSession,
    membership: AdminMembership,
):
    team = Team(
        organization_id=organization_id,
        name=payload.name,
        description=payload.description,
    )

    db.add(team)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team creation conflicts with existing data",
        ) from exc

    await db.refresh(team)

    return team
