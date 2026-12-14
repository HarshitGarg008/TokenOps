from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.agents.state import AgentName
from app.agents.tools.base import BaseTool, ToolContext
from app.db.session import AsyncSessionLocal
from app.services.budget_service import budget_service


class BudgetArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BudgetStatusTool(BaseTool):
    name = "get_budget_status"

    description = (
        "Retrieve monthly budget, spending, utilization, "
        "remaining allowance and budget warnings"
    )

    args_schema = BudgetArguments

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "budget_agent",
        "optimization_agent",
        "cost_agent",
    })

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:

        async with AsyncSessionLocal() as db:
            response = await budget_service.get_budget(
                db=db,
                organization_id=UUID(
                    context.organization_id
                ),
            )

        return response.model_dump(mode="json")