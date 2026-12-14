from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class BudgetAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("budget_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are an AI budget management specialist. "
                "Analyze the current monthly budget, spending, "
                "remaining allowance and utilization. "
                "Explain whether enforcement is enabled. "
                "Identify budget warnings and exhaustion. "
                "If costs are unknown, explain that spending "
                "may be incomplete. Never modify budgets."
            ),
            tools=(
                ("get_budget_status", {}),
            ),
        )