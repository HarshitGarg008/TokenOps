from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession
from app.models.refresh_token import RefreshToken


class SessionRepository:
    async def create_session(
        self,
        db: AsyncSession,
        user_id: UUID,
        expires_at: datetime,
        user_agent: str | None = None,
    ) -> AuthSession:

        session = AuthSession(
            user_id=user_id,
            expires_at=expires_at,
            user_agent=user_agent,
        )

        db.add(session)
        await db.flush()

        return session

    async def create_refresh_token(
        self,
        db: AsyncSession,
        session_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:

        token = RefreshToken(
            session_id=session_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        db.add(token)
        await db.flush()

        return token

    async def get_session(
        self,
        db: AsyncSession,
        session_id: UUID,
        lock: bool = False,
    ) -> AuthSession | None:

        query = select(AuthSession).where(AuthSession.id == session_id)

        if lock:
            query = query.with_for_update()

        result = await db.execute(query)

        return result.scalar_one_or_none()

    async def get_refresh_token(
        self,
        db: AsyncSession,
        token_hash: str,
        lock: bool = False,
    ) -> RefreshToken | None:

        query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)

        if lock:
            query = query.with_for_update()

        result = await db.execute(query)

        return result.scalar_one_or_none()

    async def get_user_sessions(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> list[AuthSession]:

        query = (
            select(AuthSession)
            .where(AuthSession.user_id == user_id)
            .order_by(AuthSession.created_at.desc())
        )

        result = await db.execute(query)

        return list(result.scalars().all())

    async def revoke_all_sessions(
        self,
        db: AsyncSession,
        user_id: UUID,
        now: datetime,
    ) -> None:

        query = (
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

        await db.execute(query)


session_repository = SessionRepository()
