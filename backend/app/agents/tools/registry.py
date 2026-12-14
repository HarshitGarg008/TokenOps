import math
import re

from app.agents.state import AgentName
from app.agents.tools.base import BaseTool
from app.agents.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if not isinstance(tool, BaseTool):
            raise TypeError("Tool must inherit from BaseTool")

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]{1,64}",
            tool.name,
        ):
            raise ValueError("Invalid tool name")

        if not tool.description.strip():
            raise ValueError("Tool description is required")

        if not math.isfinite(tool.timeout_seconds) or tool.timeout_seconds <= 0:
            raise ValueError("Tool timeout must be positive and finite")

        if tool.name in self._tools:
            raise ToolAlreadyRegisteredError(
                f"Tool '{tool.name}' is already registered"
            )

        self._tools[tool.name] = tool

    def unregister(self, tool_name: str) -> None:
        if tool_name not in self._tools:
            raise ToolNotFoundError(f"Tool '{tool_name}' is not registered")

        del self._tools[tool_name]

    def get(self, tool_name: str) -> BaseTool:
        if tool_name not in self._tools:
            raise ToolNotFoundError(f"Tool '{tool_name}' is not registered")

        return self._tools[tool_name]

    def exists(self, tool_name: str) -> bool:
        return tool_name in self._tools

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def get_tools_for_agent(
        self,
        agent_name: AgentName,
    ) -> list[BaseTool]:
        return [tool for tool in self._tools.values() if tool.is_allowed(agent_name)]

    def get_tool_definitions(
        self,
        agent_name: AgentName,
    ) -> list[dict[str, object]]:
        return [tool.get_definition() for tool in self.get_tools_for_agent(agent_name)]

    @property
    def count(self) -> int:
        return len(self._tools)


tool_registry = ToolRegistry()
