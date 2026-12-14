from app.agents.nodes.base_agent import (
    AgentResult,
    SpecializedAgent,
)
from app.agents.state import AgentState


class GeneralAgent(SpecializedAgent):
    def __init__(self):
        super().__init__("general_agent")

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return await self.analyze(
            state=state,
            instructions=(
                "You are the general TokenOps AI assistant. "
                "Help users understand LLM gateways, "
                "AI infrastructure, token consumption, "
                "cost management, routing, caching and RAG. "
                "Do not invent organization-specific data. "
                "Explain when specialized analysis is needed. "
                "Answer general questions clearly."
            ),
        )
