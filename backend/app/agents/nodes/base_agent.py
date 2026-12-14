from abc import ABC, abstractmethod
from datetime import UTC, datetime
from time import perf_counter

from langchain_core.messages import AIMessage

from app.agents.state import (
    AgentExecutionStep,
    AgentName,
    AgentState,
    ToolExecutionResult,
)
from app.agents.tools.base import ToolContext
from app.agents.tools.executor import tool_executor


class BaseAgent(ABC):
    def __init__(self, name: AgentName):
        self.name = name

    @abstractmethod
    def process(self, state: AgentState) -> str:
        """
        Execute agent-specific business logic.
        """
        raise NotImplementedError

    def execute(self, state: AgentState) -> dict:

        started_at = perf_counter()

        response = self.process(state)

        latency_ms = (perf_counter() - started_at) * 1000

        execution_step = AgentExecutionStep(
            step_number=state["step_count"] + 1,
            agent_name=self.name,
            action="agent_execution",
            status="completed",
            latency_ms=latency_ms,
            timestamp=datetime.now(UTC).isoformat(),
        )

        return {
            "current_agent": self.name,
            "next_agent": "supervisor",
            "messages": [
                AIMessage(
                    content=response,
                    name=self.name,
                )
            ],
            "visited_agents": [self.name],
            "execution_steps": [execution_step],
            "step_count": 1,
            "total_node_latency_ms": latency_ms,
        }

    async def execute_tool(
        self,
        *,
        state: AgentState,
        tool_name: str,
        arguments: dict[str, object],
    ) -> ToolExecutionResult:

        context = ToolContext(
            organization_id=state["organization_id"],
            user_id=state["user_id"],
            team_id=state["team_id"],
            agent_name=self.name,
            run_id=state["run_id"],
        )

        return await tool_executor.execute(
            tool_name=tool_name,
            arguments=arguments,
            context=context,
        )
