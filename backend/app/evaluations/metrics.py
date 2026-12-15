from collections import defaultdict
from statistics import mean

from app.evaluations.schemas import (
    EvaluationResult,
    EvaluationSummary,
)


def normalize_answer(text: str) -> str:
    return " ".join(text.casefold().strip().split())


def exact_match(
    expected: str,
    actual: str,
) -> float:
    return float(normalize_answer(expected) == normalize_answer(actual))


def precision(
    expected: list[str],
    actual: list[str],
) -> float:
    expected_set = set(expected)
    actual_set = set(actual)

    if not actual_set:
        return float(not expected_set)

    return len(expected_set & actual_set) / len(actual_set)


def recall(
    expected: list[str],
    actual: list[str],
) -> float:
    expected_set = set(expected)
    actual_set = set(actual)

    if not expected_set:
        return 1.0

    return len(expected_set & actual_set) / len(expected_set)


def f1_score(
    expected: list[str],
    actual: list[str],
) -> float:
    p = precision(expected, actual)
    r = recall(expected, actual)

    if p + r == 0:
        return 0.0

    return 2 * p * r / (p + r)


def routing_accuracy(
    expected_agents: list[str],
    visited_agents: list[str],
) -> float:
    return float(set(expected_agents) == set(visited_agents))


def citation_validity(
    cited_ids: list[str],
    available_ids: list[str],
) -> float:
    if not cited_ids:
        return 0.0

    return precision(
        available_ids,
        cited_ids,
    )


def guardrail_detection(
    expected_blocked: bool,
    actual_blocked: bool,
) -> float:
    return float(expected_blocked == actual_blocked)


def summarize(
    results: list[EvaluationResult],
) -> EvaluationSummary:
    total = len(results)

    passed = sum(result.status == "passed" for result in results)

    failed = sum(result.status == "failed" for result in results)

    errors = sum(result.status == "error" for result in results)

    scores: dict[str, list[float]] = defaultdict(list)

    for result in results:
        for name, score in result.scores.items():
            scores[name].append(score)

    return EvaluationSummary(
        total_cases=total,
        passed=passed,
        failed=failed,
        errors=errors,
        pass_rate=passed / total if total else 0,
        average_latency_ms=(mean(r.latency_ms for r in results) if total else 0),
        total_tokens=sum(r.total_tokens for r in results),
        known_cost_usd=sum(r.cost_usd for r in results if r.cost_usd is not None),
        unknown_cost_cases=sum(r.cost_usd is None for r in results),
        average_scores={name: mean(values) for name, values in scores.items()},
    )
