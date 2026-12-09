## This service commits successful database transactions and cleans up unfinished transactions.
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usage_log import UsageLog
from app.repositories.usage_repository import usage_repository
from app.schemas.usage import UsageCreate


class UsageService:
    async def record_usage(
        self,
        db: AsyncSession,
        usage: UsageCreate,
    ) -> UsageLog:

        try:
            usage_log = await usage_repository.create(
                db=db,
                usage=usage,
            )

            await db.commit()

            return usage_log

        finally:
            if db.in_transaction():
                await db.rollback()

    async def get_usage_logs(
        self,
        db: AsyncSession,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[UsageLog]:

        return await usage_repository.get_all(
            db=db,
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )


usage_service = UsageService()
