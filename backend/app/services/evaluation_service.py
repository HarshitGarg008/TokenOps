from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.evaluations.runner import evaluation_runner
from app.evaluations.schemas import (
    EvaluationHistoryResponse,
    EvaluationRunListResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
)
from app.repositories.evaluation_repository import (
    evaluation_repository,
)


class EvaluationService:
    async def execute(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        user_id: UUID,
        request: EvaluationRunRequest,
    ) -> EvaluationRunResponse:

        data = await evaluation_runner.run(
            category=request.category,
            organization_id=organization_id,
            user_id=user_id,
            model=request.model,
        )

        run = await evaluation_repository.create(
            db,
            organization_id=organization_id,
            user_id=user_id,
            data=data,
        )

        return EvaluationRunResponse.model_validate(run)

    async def get_run(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        run_id: UUID,
    ) -> EvaluationRunResponse | None:

        run = await evaluation_repository.get_by_id(
            db,
            organization_id=organization_id,
            run_id=run_id,
        )

        if run is None:
            return None

        return EvaluationRunResponse.model_validate(run)

    async def list_runs(
        self,
        db: AsyncSession,
        *,
        organization_id: UUID,
        page: int,
        page_size: int,
    ) -> EvaluationRunListResponse:

        runs, total = await evaluation_repository.list_runs(
            db,
            organization_id=organization_id,
            page=page,
            page_size=page_size,
        )

        return EvaluationRunListResponse(
            items=[EvaluationHistoryResponse.model_validate(run) for run in runs],
            total=total,
            page=page,
            page_size=page_size,
        )


evaluation_service = EvaluationService()
