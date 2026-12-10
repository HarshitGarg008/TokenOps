from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Response, status
from fastapi.security import (
    APIKeyHeader,
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.permissions import OrganizationRole
from app.core.rate_limiter import (
    RateLimiterUnavailableError,
    rate_limiter,
)
from app.core.security import decode_access_token, hash_api_key
from app.db.session import get_db
from app.models.api_key import APIKey
from app.models.auth_session import AuthSession
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.team import Team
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

    stmt = (
        select(OrganizationMember)
        .join(
            Organization,
            Organization.id == OrganizationMember.organization_id,
        )
        .where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user.id,
            Organization.is_active.is_(True),
        )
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


## We can reuse this dependency for analytics, usage logs and other administrative endpoints.
AdminMembership = Annotated[
    OrganizationMember,
    Depends(
        require_roles(
            OrganizationRole.OWNER,
            OrganizationRole.ADMIN,
        )
    ),
]


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

api_key_scheme = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)


async def get_current_api_key(
    db: DatabaseSession,
    raw_key: Annotated[
        str | None,
        Depends(api_key_scheme),
    ],
) -> APIKey:

    if not raw_key or not raw_key.startswith("tkops_"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )

    stmt = (
        select(APIKey)
        .join(
            Organization,
            Organization.id == APIKey.organization_id,
        )
        .where(
            APIKey.key_hash == hash_api_key(raw_key),
            APIKey.is_active.is_(True),
            Organization.is_active.is_(True),
        )
    )

    result = await db.execute(stmt)
    api_key = result.scalar_one_or_none()

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key",
        )

    if api_key.team_id is not None:
        stmt = select(Team.id).where(
            Team.id == api_key.team_id,
            Team.organization_id == api_key.organization_id,
            Team.is_active.is_(True),
        )

        result = await db.execute(stmt)

        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key team is inactive or unavailable",
            )

    return api_key


CurrentAPIKey = Annotated[
    APIKey,
    Depends(get_current_api_key),
]


async def enforce_rate_limit(
    api_key: CurrentAPIKey,
    response: Response,
) -> APIKey:

    if not settings.RATE_LIMIT_ENABLED:
        return api_key

    try:
        result = await rate_limiter.check(
            api_key_id=api_key.id,
        )

    except RateLimiterUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limiting service temporarily unavailable",
            headers={
                "Retry-After": "5",
            },
        ) from exc

    headers = {
        "X-RateLimit-Limit": str(result.limit),
        "X-RateLimit-Remaining": str(result.remaining),
        "X-RateLimit-Reset": str(result.retry_after),
    }

    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="API rate limit exceeded",
            headers={
                **headers,
                "Retry-After": str(result.retry_after),
            },
        )

    for name, value in headers.items():
        response.headers[name] = value

    return api_key


RateLimitedAPIKey = Annotated[
    APIKey,
    Depends(enforce_rate_limit),
]
