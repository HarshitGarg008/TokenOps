## The repository is responsible only for database operations.

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usage_log import UsageLog
from app.schemas.usage import UsageCreate


class UsageRepository:
    async def create(
        self,
        db: AsyncSession,
        usage: UsageCreate,
    ) -> UsageLog:

        usage_log = UsageLog(**usage.model_dump())

        db.add(usage_log)

        await db.flush()
        await db.refresh(usage_log)

        return usage_log

    async def get_all(
        self,
        db: AsyncSession,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[UsageLog]:

        query = (
            select(UsageLog)
            .where(UsageLog.organization_id == organization_id)
            .order_by(
                UsageLog.created_at.desc(),
                UsageLog.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        result = await db.execute(query)

        return list(result.scalars().all())


usage_repository = UsageRepository()
