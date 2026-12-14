from app.agents.tools.diagnostic_tools import (
    CostEstimateTool,
    HealthCheckTool,
)
from app.agents.tools.registry import (
    ToolRegistry,
    tool_registry,
)


def register_default_tools(
    registry: ToolRegistry = tool_registry,
) -> None:
    tools = (
        HealthCheckTool(),
        CostEstimateTool(),
    )

    for tool in tools:
        if not registry.exists(tool.name):
            registry.register(tool)
