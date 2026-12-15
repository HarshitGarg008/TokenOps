from dataclasses import replace

from app.agents.reliability.idempotency import (
    build_operation_key,
)
from app.agents.reliability.tool_approval import (
    tool_fingerprint,
)
from app.agents.tools.base import ToolContext


def make_operation_key(**overrides):
    data = {
        "organization_id": "org-1",
        "user_id": "user-1",
        "run_id": "run-1",
        "operation": "llm_completion",
        "payload": {"model": "smart-model"},
    }

    data.update(overrides)

    return build_operation_key(**data)


def make_context():
    return ToolContext(
        organization_id="org-1",
        user_id="user-1",
        run_id="run-1",
        agent_name="budget_agent",
    )


def test_operation_key_deterministic():
    assert make_operation_key() == make_operation_key()


def test_operation_key_tenant_isolation():
    assert make_operation_key() != make_operation_key(organization_id="org-2")


def test_operation_key_user_isolation():
    assert make_operation_key() != make_operation_key(user_id="user-2")


def test_operation_key_run_isolation():
    assert make_operation_key() != make_operation_key(run_id="run-2")


def test_operation_key_payload_isolation():
    assert make_operation_key() != make_operation_key(payload={"model": "fast-model"})


def test_operation_key_argument_order():
    first = make_operation_key(payload={"a": 1, "b": 2})

    second = make_operation_key(payload={"b": 2, "a": 1})

    assert first == second


def test_tool_fingerprint_deterministic():
    context = make_context()

    first = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    second = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    assert first == second


def test_tool_argument_tampering():
    context = make_context()

    first = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    second = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 10000},
    )

    assert first != second


def test_tool_approval_tenant_isolation():
    context = make_context()

    first = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    second = tool_fingerprint(
        context=replace(
            context,
            organization_id="org-2",
        ),
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    assert first != second


def test_tool_approval_run_isolation():
    context = make_context()

    first = tool_fingerprint(
        context=context,
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    second = tool_fingerprint(
        context=replace(
            context,
            run_id="run-2",
        ),
        tool_name="update_budget",
        arguments={"amount": 100},
    )

    assert first != second
