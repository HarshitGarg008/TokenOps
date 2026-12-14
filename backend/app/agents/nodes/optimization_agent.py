from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class OptimizationAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("optimization_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are an AI infrastructure optimization "
                "specialist. Analyze spending, token usage, "
                "model performance, latency and budget. "
                "Recommend improvements involving model "
                "selection, caching, prompt efficiency and "
                "request optimization. Prioritize changes "
                "by potential impact and implementation effort. "
                "Do not invent savings percentages. "
                "Clearly state assumptions and quality "
                "tradeoffs. Recommend changes only; "
                "never execute configuration modifications."
            ),
            tools=(
                ("get_usage_summary", {"days": 30}),
                ("get_cost_by_model", {"days": 30}),
                ("get_cost_by_provider", {"days": 30}),
                ("get_token_distribution", {"days": 30}),
                ("get_latency", {"days": 30}),
                ("get_budget_status", {}),
            ),
        )
