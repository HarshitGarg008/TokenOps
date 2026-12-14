from app.agents.tools.analytics_tools import (
    CostByModelTool,
    CostByProviderTool,
    DailyUsageTool,
    LatencyTool,
    TokenDistributionTool,
    UsageSummaryTool,
)
from app.agents.tools.budget_tools import BudgetStatusTool
from app.agents.tools.diagnostic_tools import (
    CostEstimateTool,
    HealthCheckTool,
)
from app.agents.tools.knowledge_tools import KnowledgeQueryTool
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
        UsageSummaryTool(),
        CostByModelTool(),
        CostByProviderTool(),
        DailyUsageTool(),
        LatencyTool(),
        TokenDistributionTool(),
        BudgetStatusTool(),
        KnowledgeQueryTool(),
    )

    for tool in tools:
        if not registry.exists(tool.name):
            registry.register(tool)
