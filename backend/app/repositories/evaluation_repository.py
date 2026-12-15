from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.evaluation_run import EvaluationRun


class EvaluationRepository:
    async def create(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        user_id: UUID,
        data: dict,
    ) -> EvaluationRun:

        run = EvaluationRun(
            organization_id=organization_id,
            user_id=user_id,
            category=data["category"],
            model=data["model"],
            dataset_version="1.0",
            summary=data["summary"],
            results=data["results"],
        )

        db.add(run)

        await db.commit()
        await db.refresh(run)

        return run

    async def get_by_id(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        run_id: UUID,
    ) -> EvaluationRun | None:

        statement = select(EvaluationRun).where(
            EvaluationRun.id == run_id,
            EvaluationRun.organization_id == organization_id,
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def list_runs(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[EvaluationRun], int]:

        condition = EvaluationRun.organization_id == organization_id

        count_statement = (
            select(func.count()).select_from(EvaluationRun).where(condition)
        )

        total = await db.scalar(count_statement)

        statement = (
            select(EvaluationRun)
            .where(condition)
            .order_by(
                EvaluationRun.created_at.desc(),
                EvaluationRun.id.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await db.execute(statement)

        return list(result.scalars().all()), total or 0


evaluation_repository = EvaluationRepository()
