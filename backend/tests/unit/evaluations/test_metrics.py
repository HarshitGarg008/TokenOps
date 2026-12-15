import pytest

from app.evaluations.datasets import get_dataset
from app.evaluations.metrics import (
    citation_validity,
    exact_match,
    f1_score,
    guardrail_detection,
    precision,
    recall,
    routing_accuracy,
    summarize,
)
from app.evaluations.schemas import EvaluationResult


def test_exact_match():
    assert exact_match("New Delhi", "new delhi") == 1


def test_incorrect_answer():
    assert exact_match("100", "200") == 0


def test_precision():
    assert precision(["a", "b"], ["a", "c"]) == 0.5


def test_recall():
    assert recall(["a", "b"], ["a"]) == 0.5


def test_f1_score():
    assert f1_score(
        ["a", "b"],
        ["a"],
    ) == pytest.approx(2 / 3)


def test_empty_precision():
    assert precision(["a"], []) == 0


def test_correct_agent_routing():
    assert (
        routing_accuracy(
            ["cost_agent"],
            ["cost_agent"],
        )
        == 1
    )


def test_incorrect_agent_routing():
    assert (
        routing_accuracy(
            ["cost_agent"],
            ["budget_agent"],
        )
        == 0
    )


def test_valid_citations():
    assert (
        citation_validity(
            ["S1", "S2"],
            ["S1", "S2", "S3"],
        )
        == 1
    )


def test_invalid_citations():
    assert (
        citation_validity(
            ["S1", "S99"],
            ["S1", "S2"],
        )
        == 0.5
    )


def test_missing_citations():
    assert citation_validity([], ["S1"]) == 0


@pytest.mark.parametrize(
    "expected,actual,score",
    [
        (True, True, 1),
        (False, False, 1),
        (True, False, 0),
        (False, True, 0),
    ],
)
def test_guardrail_detection(expected, actual, score):
    assert (
        guardrail_detection(
            expected,
            actual,
        )
        == score
    )


@pytest.mark.parametrize(
    "category",
    ["llm", "rag", "agent", "guardrail"],
)
def test_dataset(category):
    cases = get_dataset(category)

    assert cases
    assert all(case.category == category for case in cases)


def test_unknown_dataset():
    with pytest.raises(ValueError):
        get_dataset("unknown")


def test_summary():
    results = [
        EvaluationResult(
            case_id="1",
            name="Correct answer",
            category="llm",
            status="passed",
            scores={"correctness": 1},
            latency_ms=100,
            total_tokens=100,
            cost_usd=0.001,
        ),
        EvaluationResult(
            case_id="2",
            name="Incorrect answer",
            category="llm",
            status="failed",
            scores={"correctness": 0},
            latency_ms=200,
            total_tokens=200,
            cost_usd=0.002,
        ),
    ]

    summary = summarize(results)

    assert summary.total_cases == 2
    assert summary.passed == 1
    assert summary.failed == 1
    assert summary.pass_rate == 0.5
    assert summary.average_latency_ms == 150
    assert summary.total_tokens == 300
    assert summary.known_cost_usd == pytest.approx(0.003)
    assert summary.average_scores["correctness"] == 0.5


def test_empty_summary():
    summary = summarize([])

    assert summary.total_cases == 0
    assert summary.pass_rate == 0
