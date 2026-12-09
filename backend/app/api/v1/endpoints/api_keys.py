## We want to retain the identity of applications that previously consumed tokens.
## Revocation disables the key while preserving its metadata for future historical usage analysis.

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.api.dependencies import (
    DatabaseSession,
    require_roles,
)
from app.core.permissions import OrganizationRole
from app.core.security import generate_api_key, hash_api_key
from app.models.api_key import APIKey
from app.models.organization_member import OrganizationMember
from app.models.team import Team
from app.schemas.api_key import (
    APIKeyCreate,
    APIKeyCreated,
    APIKeyResponse,
)

router = APIRouter(
    prefix="/organizations/{organization_id}/api-keys",
    tags=["API Keys"],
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


@router.post(
    "",
    response_model=APIKeyCreated,
    status_code=status.HTTP_201_CREATED,
)
async def create_api_key(
    organization_id: UUID,
    payload: APIKeyCreate,
    db: DatabaseSession,
    membership: AdminMembership,
    response: Response,
):
    if payload.team_id is not None:
        stmt = select(Team).where(
            Team.id == payload.team_id,
            Team.organization_id == organization_id,
            Team.is_active.is_(True),
        )

        result = await db.execute(stmt)
        team = result.scalar_one_or_none()

        if team is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found",
            )

    raw_key = generate_api_key()

    api_key = APIKey(
        organization_id=organization_id,
        team_id=payload.team_id,
        created_by=membership.user_id,
        name=payload.name,
        key_prefix=raw_key[:14],
        key_hash=hash_api_key(raw_key),
    )

    db.add(api_key)

    await db.commit()
    await db.refresh(api_key)

    response.headers["Cache-Control"] = "no-store"

    return APIKeyCreated(
        **APIKeyResponse.model_validate(api_key).model_dump(),
        api_key=raw_key,
    )


@router.get(
    "",
    response_model=list[APIKeyResponse],
)
async def list_api_keys(
    organization_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):
    stmt = (
        select(APIKey)
        .where(APIKey.organization_id == organization_id)
        .order_by(APIKey.created_at.desc())
    )

    result = await db.execute(stmt)

    return result.scalars().all()


@router.delete(
    "/{api_key_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_api_key(
    organization_id: UUID,
    api_key_id: UUID,
    db: DatabaseSession,
    membership: AdminMembership,
):
    stmt = select(APIKey).where(
        APIKey.id == api_key_id,
        APIKey.organization_id == organization_id,
    )

    result = await db.execute(stmt)
    api_key = result.scalar_one_or_none()

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )

    if api_key.is_active:
        api_key.is_active = False
        api_key.revoked_at = datetime.now(UTC)

        await db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
