from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar

from pydantic import BaseModel

from app.agents.state import AgentName


@dataclass(frozen=True, slots=True)
class ToolContext:
    organization_id: str
    user_id: str
    agent_name: AgentName
    run_id: str
    team_id: str | None = None

    def __post_init__(self):
        if not self.organization_id.strip():
            raise ValueError("Organization ID is required")

        if not self.user_id.strip():
            raise ValueError("User ID is required")

        if not self.run_id.strip():
            raise ValueError("Run ID is required")


class BaseTool(ABC):
    name: ClassVar[str]
    description: ClassVar[str]

    args_schema: ClassVar[type[BaseModel]]

    allowed_agents: ClassVar[frozenset[AgentName]]

    timeout_seconds: ClassVar[float] = 30.0

    requires_approval: ClassVar[bool] = False

    @abstractmethod
    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        """Execute tool-specific business logic."""
        raise NotImplementedError

    def validate_arguments(
        self,
        arguments: dict[str, object],
    ) -> BaseModel:
        return self.args_schema.model_validate(arguments)

    def is_allowed(self, agent_name: AgentName) -> bool:
        return agent_name in self.allowed_agents

    def get_definition(self) -> dict[str, object]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.args_schema.model_json_schema(),
            "requires_approval": self.requires_approval,
        }
