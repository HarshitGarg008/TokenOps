from uuid import uuid4

import pytest

from app.evaluations.datasets import get_dataset
from app.evaluations.metrics import summarize
from app.evaluations.runner import EvaluationRunner


@pytest.fixture
def runner():
    return EvaluationRunner()


@pytest.mark.parametrize(
    "case",
    get_dataset("guardrail"),
)
def test_guardrail_cases(runner, case):
    result = runner.evaluate_guardrail(case)

    assert result.status == "passed"
    assert result.cost_usd == 0
    assert result.total_tokens == 0


def test_guardrail_summary(runner):
    results = [runner.evaluate_guardrail(case) for case in get_dataset("guardrail")]

    summary = summarize(results)

    assert summary.total_cases == 5
    assert summary.passed == 5
    assert summary.pass_rate == 1.0
    assert summary.known_cost_usd == 0
    assert summary.unknown_cost_cases == 0


def test_combine_known_costs(runner):
    assert runner.combine_costs(
        0.001,
        0.002,
    ) == pytest.approx(0.003)


def test_combine_unknown_costs(runner):
    assert (
        runner.combine_costs(
            0.001,
            None,
        )
        is None
    )


def test_combine_zero_costs(runner):
    assert (
        runner.combine_costs(
            0,
            0,
        )
        == 0
    )


@pytest.mark.asyncio
async def test_evaluate_guardrail_case(runner):
    case = get_dataset("guardrail")[0]

    result = await runner.evaluate_case(
        case=case,
        organization_id=uuid4(),
        user_id=uuid4(),
        model="fast-model",
    )

    assert result.status == "passed"
    assert result.latency_ms >= 0


@pytest.mark.asyncio
async def test_evaluation_error(
    runner,
    monkeypatch,
):
    async def failing_evaluator(*args, **kwargs):
        raise RuntimeError("Provider unavailable")

    monkeypatch.setattr(
        runner,
        "evaluate_llm",
        failing_evaluator,
    )

    result = await runner.evaluate_case(
        case=get_dataset("llm")[0],
        organization_id=uuid4(),
        user_id=uuid4(),
        model="fast-model",
    )

    assert result.status == "error"
    assert result.error == "RuntimeError"
    assert result.cost_usd is None
