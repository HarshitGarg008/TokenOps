from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class CostAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("cost_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are an AI FinOps cost analyst. "
                "Analyze total expenditure, request volume, "
                "token consumption, model-level costs and "
                "provider-level costs. Identify the largest "
                "cost contributors. Explain unknown costs "
                "and recommend evidence-based improvements. "
                "State the reporting period explicitly."
            ),
            tools=(
                ("get_usage_summary", {"days": 30}),
                ("get_cost_by_model", {"days": 30}),
                ("get_cost_by_provider", {"days": 30}),
                ("get_token_distribution", {"days": 30}),
            ),
        )
