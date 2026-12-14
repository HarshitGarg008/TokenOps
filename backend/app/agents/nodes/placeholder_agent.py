## These agents will not query PostgreSQL, call an LLM or perform any real analytics yet.
## Their purpose is to validate the graph infrastructure.
from app.agents.nodes.base_agent import BaseAgent
from app.agents.state import AgentName, AgentState


class PlaceholderAgent(BaseAgent):
    def __init__(
        self,
        name: AgentName,
        description: str,
    ):
        super().__init__(name)
        self.description = description

    def process(self, state: AgentState) -> str:

        return (
            f"[Simulation] {self.name}: "
            f"{self.description}. "
            f"Objective: {state['objective']}"
        )
