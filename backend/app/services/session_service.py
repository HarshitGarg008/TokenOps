import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
)
from app.models.auth_session import AuthSession
from app.repositories.session_repository import (
    session_repository,
)
from app.repositories.user_repository import user_repository
from app.schemas.auth import TokenResponse

logger = logging.getLogger(__name__)


class SessionService:
    @staticmethod
    def unauthorized() -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
            headers={"WWW-Authenticate": "Bearer"},
        )

    async def issue_token_pair(
        self,
        db: AsyncSession,
        session: AuthSession,
    ) -> TokenResponse:

        refresh_token = generate_refresh_token()

        await session_repository.create_refresh_token(
            db=db,
            session_id=session.id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=session.expires_at,
        )

        access_token = create_access_token(
            user_id=session.user_id,
            session_id=session.id,
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=(settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60),
        )

    async def create_login_session(
        self,
        db: AsyncSession,
        user_id: UUID,
        user_agent: str | None = None,
    ) -> TokenResponse:

        expires_at = datetime.now(UTC) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

        session = await session_repository.create_session(
            db=db,
            user_id=user_id,
            expires_at=expires_at,
            user_agent=(user_agent[:500] if user_agent else None),
        )

        tokens = await self.issue_token_pair(
            db,
            session,
        )

        await db.commit()

        return tokens

    async def refresh(
        self,
        db: AsyncSession,
        refresh_token: str,
    ) -> TokenResponse:

        token_hash = hash_refresh_token(refresh_token)

        token = await session_repository.get_refresh_token(
            db,
            token_hash,
        )

        if token is None:
            raise self.unauthorized()

        # Lock the session before rotating its tokens.
        session = await session_repository.get_session(
            db,
            token.session_id,
            lock=True,
        )

        if session is None:
            raise self.unauthorized()

        # Reload after obtaining the session lock.
        await db.refresh(token)

        now = datetime.now(UTC)

        if session.revoked_at is not None or session.expires_at <= now:
            raise self.unauthorized()

        # A previously consumed refresh token was reused.
        if token.used_at is not None:
            session.revoked_at = now

            await db.commit()

            logger.warning(
                "Refresh token reuse detected for session %s",
                session.id,
            )

            raise self.unauthorized()

        if token.expires_at <= now:
            raise self.unauthorized()

        user = await user_repository.get_by_id(
            db,
            session.user_id,
        )

        if user is None or not user.is_active:
            session.revoked_at = now
            await db.commit()

            raise self.unauthorized()

        token.used_at = now
        session.last_used_at = now

        tokens = await self.issue_token_pair(
            db,
            session,
        )

        await db.commit()

        return tokens

    async def logout(
        self,
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
    ) -> None:

        session = await session_repository.get_session(
            db,
            session_id,
            lock=True,
        )

        if session is None or session.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        if session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)

        await db.commit()

    async def logout_all(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> None:

        await session_repository.revoke_all_sessions(
            db=db,
            user_id=user_id,
            now=datetime.now(UTC),
        )

        await db.commit()

    async def get_sessions(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> list[AuthSession]:

        return await session_repository.get_user_sessions(
            db,
            user_id,
        )


session_service = SessionService()
