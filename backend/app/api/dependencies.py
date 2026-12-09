from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import OrganizationRole
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.auth_session import AuthSession
from app.models.organization_member import OrganizationMember
from app.models.user import User
from app.repositories.session_repository import (
    session_repository,
)
from app.repositories.user_repository import user_repository

bearer_scheme = HTTPBearer(auto_error=False)

DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_db),
]


async def get_current_session(
    db: DatabaseSession,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> AuthSession:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise credentials_exception

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = UUID(payload["sub"])
        session_id = UUID(payload["sid"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ) as exc:
        raise credentials_exception from exc

    session = await session_repository.get_session(
        db,
        session_id,
    )

    if (
        session is None
        or session.user_id != user_id
        or session.revoked_at is not None
        or session.expires_at <= datetime.now(UTC)
    ):
        raise credentials_exception

    return session


CurrentSession = Annotated[
    AuthSession,
    Depends(get_current_session),
]


async def get_current_user(
    db: DatabaseSession,
    session: CurrentSession,
) -> User:

    user = await user_repository.get_by_id(
        db,
        session.user_id,
    )

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive user",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_organization_membership(
    organization_id: UUID,
    db: DatabaseSession,
    user: CurrentUser,
) -> OrganizationMember:

    stmt = select(OrganizationMember).where(
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.user_id == user.id,
    )

    result = await db.execute(stmt)
    membership = result.scalar_one_or_none()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this organization",
        )

    return membership


CurrentMembership = Annotated[
    OrganizationMember,
    Depends(get_organization_membership),
]


def require_roles(*allowed_roles: OrganizationRole):

    async def check_role(
        membership: CurrentMembership,
    ) -> OrganizationMember:

        if membership.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )

        return membership

    return check_role


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]
