
from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class AnomalyAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("anomaly_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are an AI usage anomaly analyst. "
                "Analyze daily request counts, token usage "
                "and expenditure. Identify unusual changes "
                "relative to historical observations. "
                "Distinguish suspected anomalies from "
                "confirmed incidents. Do not claim a root "
                "cause without supporting evidence. "
                "Report insufficient data when applicable."
            ),
            tools=(
                ("get_daily_usage", {"days": 30}),
                ("get_usage_summary", {"days": 30}),
                ("get_latency", {"days": 30}),
            ),
        )