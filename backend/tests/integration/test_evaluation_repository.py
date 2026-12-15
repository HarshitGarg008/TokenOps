from uuid import uuid4

import pytest

from app.repositories.evaluation_repository import (
    evaluation_repository,
)


def make_evaluation_data():
    return {
        "category": "guardrail",
        "model": None,
        "summary": {
            "total_cases": 1,
            "passed": 1,
            "failed": 0,
            "errors": 0,
            "pass_rate": 1.0,
            "average_latency_ms": 1.0,
            "total_tokens": 0,
            "known_cost_usd": 0.0,
            "unknown_cost_cases": 0,
            "average_scores": {
                "guardrail_accuracy": 1.0,
            },
        },
        "results": [
            {
                "case_id": "guardrail-test",
                "name": "Normal request",
                "category": "guardrail",
                "status": "passed",
                "scores": {
                    "guardrail_accuracy": 1.0,
                },
            }
        ],
    }


@pytest.mark.asyncio
async def test_create_evaluation_run(
    db,
    organization,
):
    run = await evaluation_repository.create(
        db,
        organization_id=organization.id,
        user_id=None,
        data=make_evaluation_data(),
    )

    assert run.id is not None
    assert run.organization_id == organization.id
    assert run.category == "guardrail"
    assert run.summary["passed"] == 1


@pytest.mark.asyncio
async def test_get_evaluation_run(
    db,
    organization,
):
    run = await evaluation_repository.create(
        db,
        organization_id=organization.id,
        user_id=None,
        data=make_evaluation_data(),
    )

    result = await evaluation_repository.get_by_id(
        db,
        organization_id=organization.id,
        run_id=run.id,
    )

    assert result is not None
    assert result.id == run.id


@pytest.mark.asyncio
async def test_evaluation_tenant_isolation(
    db,
    organization,
):
    run = await evaluation_repository.create(
        db,
        organization_id=organization.id,
        user_id=None,
        data=make_evaluation_data(),
    )

    result = await evaluation_repository.get_by_id(
        db,
        organization_id=uuid4(),
        run_id=run.id,
    )

    assert result is None


@pytest.mark.asyncio
async def test_evaluation_history_pagination(
    db,
    organization,
):
    for _ in range(3):
        await evaluation_repository.create(
            db,
            organization_id=organization.id,
            user_id=None,
            data=make_evaluation_data(),
        )

    runs, total = await evaluation_repository.list_runs(
        db,
        organization_id=organization.id,
        page=1,
        page_size=2,
    )

    assert total == 3
    assert len(runs) == 2

    next_page, total = await evaluation_repository.list_runs(
        db,
        organization_id=organization.id,
        page=2,
        page_size=2,
    )

    assert total == 3
    assert len(next_page) == 1

    assert next_page[0].id not in {run.id for run in runs}


@pytest.mark.asyncio
async def test_evaluation_history_tenant_isolation(
    db,
    organization,
):
    await evaluation_repository.create(
        db,
        organization_id=organization.id,
        user_id=None,
        data=make_evaluation_data(),
    )

    runs, total = await evaluation_repository.list_runs(
        db,
        organization_id=uuid4(),
    )

    assert runs == []
    assert total == 0
