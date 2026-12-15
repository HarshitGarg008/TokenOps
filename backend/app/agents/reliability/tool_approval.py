import json
from hashlib import sha256
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agents.tools.base import ToolContext
from app.agents.tools.registry import tool_registry


class ToolApprovalRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    approval_id: str = Field(default_factory=lambda: str(uuid4()))

    organization_id: str
    user_id: str
    run_id: str
    team_id: str | None = None

    agent_name: str
    tool_name: str

    arguments: dict[str, object]
    fingerprint: str


def tool_fingerprint(
    *,
    context: ToolContext,
    tool_name: str,
    arguments: dict[str, object],
) -> str:

    payload = {
        "organization_id": context.organization_id,
        "user_id": context.user_id,
        "run_id": context.run_id,
        "team_id": context.team_id,
        "agent_name": context.agent_name,
        "tool_name": tool_name,
        "arguments": arguments,
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    return sha256(serialized.encode("utf-8")).hexdigest()


def create_tool_approval(
    *,
    context: ToolContext,
    tool_name: str,
    arguments: dict[str, object],
) -> ToolApprovalRequest:

    tool = tool_registry.get(tool_name)

    if not tool.is_allowed(context.agent_name):
        raise PermissionError("Agent is not permitted to use this tool")

    if not tool.requires_approval:
        raise ValueError("Tool does not require approval")

    validated = tool.validate_arguments(arguments).model_dump(mode="json")

    return ToolApprovalRequest(
        organization_id=context.organization_id,
        user_id=context.user_id,
        run_id=context.run_id,
        team_id=context.team_id,
        agent_name=context.agent_name,
        tool_name=tool_name,
        arguments=validated,
        fingerprint=tool_fingerprint(
            context=context,
            tool_name=tool_name,
            arguments=validated,
        ),
    )
