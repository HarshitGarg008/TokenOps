import pytest
from pydantic import ValidationError

from app.agents.reliability.structured_output import (
    parse_structured_output,
)
from app.agents.schemas import (
    SupervisorDecision,
    ToolSelection,
)


@pytest.mark.parametrize(
    "content",
    [
        '{"tool_names": ["get_usage_summary"]}',
        '```json\n{"tool_names": ["get_usage_summary"]}\n```',
        '```\n{"tool_names": ["get_usage_summary"]}\n```',
    ],
)
def test_parse_tool_selection(content):
    result = parse_structured_output(
        content,
        ToolSelection,
    )

    assert result.tool_names == ["get_usage_summary"]


def test_parse_supervisor_decision():
    content = """
    ```json
    {
        "next_agent": "cost_agent",
        "reason": "Cost analysis required",
        "task": "Analyze AI expenditure"
    }
    ```
    """

    result = parse_structured_output(
        content,
        SupervisorDecision,
    )

    assert result.next_agent == "cost_agent"


def test_invalid_json_rejected():
    with pytest.raises(ValidationError):
        parse_structured_output(
            "Invalid JSON",
            ToolSelection,
        )


def test_invalid_agent_rejected():
    with pytest.raises(ValidationError):
        parse_structured_output(
            '{"next_agent":"admin_agent","reason":"test"}',
            SupervisorDecision,
        )


def test_unexpected_fields_rejected():
    with pytest.raises(ValidationError):
        parse_structured_output(
            '{"tool_names":[],"admin":true}',
            ToolSelection,
        )
