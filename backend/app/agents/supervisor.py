from typing import ClassVar

from app.agents.state import AgentName, AgentState


class Supervisor:
    AGENT_KEYWORDS: ClassVar[dict[AgentName, tuple[str, ...]]] = {
        "cost_agent": (
            "cost",
            "expense",
            "expenditure",
            "spending",
            "tokens",
        ),
        "budget_agent": (
            "budget",
            "overspending",
            "limit",
        ),
        "routing_agent": (
            "routing",
            "model",
            "provider",
        ),
        "anomaly_agent": (
            "anomaly",
            "spike",
            "unusual",
            "abnormal",
        ),
        "rag_agent": (
            "document",
            "knowledge",
            "policy",
            "policies",
        ),
        "optimization_agent": (
            "optimize",
            "optimization",
            "reduce",
            "save",
            "efficient",
        ),
    }

    def select_agent(
        self,
        state: AgentState,
    ) -> AgentName:

        if state["step_count"] >= state["max_steps"]:
            return "finish"

        objective = state["objective"].lower()
        visited = set(state["visited_agents"])

        for agent, keywords in self.AGENT_KEYWORDS.items():
            if agent in visited:
                continue

            if any(keyword in objective for keyword in keywords):
                return agent

        if not visited:
            return "general_agent"

        return "finish"

    def execute(self, state: AgentState) -> dict:

        next_agent = self.select_agent(state)

        return {
            "current_agent": "supervisor",
            "next_agent": next_agent,
            "status": "running",
        }
