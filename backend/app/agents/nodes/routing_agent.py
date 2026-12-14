from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class RoutingAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("routing_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are an LLM routing specialist. "
                "Compare observed model expenditure, "
                "request volume and latency. Analyze "
                "provider-level usage and cost. "
                "Recommend routing improvements based "
                "on observed evidence. Do not assume "
                "cheaper models provide equivalent quality. "
                "Distinguish historical performance from "
                "predicted performance."
            ),
            tools=(
                ("get_cost_by_model", {"days": 30}),
                ("get_cost_by_provider", {"days": 30}),
                ("get_latency", {"days": 30}),
            ),
        )
