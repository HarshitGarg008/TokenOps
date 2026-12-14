import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import perf_counter

from langchain_core.messages import AIMessage

from app.agents.llm import agent_llm, cost_to_microusd
from app.agents.state import (
    AgentError,
    AgentExecutionStep,
    AgentName,
    AgentState,
    ToolExecutionResult,
)
from app.agents.tools.base import ToolContext
from app.agents.tools.executor import tool_executor

logger = logging.getLogger(__name__)


@dataclass
class AgentResult:
    content: str

    tool_results: list[ToolExecutionResult] = field(
        default_factory=list
    )

    errors: list[AgentError] = field(
        default_factory=list
    )

    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_microusd: int = 0
    unknown_cost_calls: int = 0


class BaseAgent(ABC):
    def __init__(self, name: AgentName):
        self.name = name

    @abstractmethod
    def process(self, state: AgentState) -> str:
        raise NotImplementedError

    def execute(self, state: AgentState) -> dict:
        started_at = perf_counter()

        result = AgentResult(
            content=self.process(state),
        )

        return self.build_update(
            state=state,
            result=result,
            started_at=started_at,
        )

    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:

        return AgentResult(
            content=self.process(state),
        )

    async def aexecute(
        self,
        state: AgentState,
    ) -> dict:

        started_at = perf_counter()

        try:
            result = await self.aprocess(state)

        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Agent %s failed: %s",
                self.name,
                type(exc).__name__,
            )

            result = AgentResult(
                content=(
                    f"{self.name} could not complete "
                    "its analysis."
                ),
                errors=[
                    self.build_error(
                        error_type=type(exc).__name__,
                        message="Agent execution failed",
                    )
                ],
            )

        return self.build_update(
            state=state,
            result=result,
            started_at=started_at,
        )

    def build_error(
        self,
        *,
        error_type: str,
        message: str,
        retryable: bool = False,
    ) -> AgentError:

        return AgentError(
            agent=self.name,
            error_type=error_type,
            message=message,
            retryable=retryable,
            timestamp=datetime.now(UTC).isoformat(),
        )

    def build_update(
        self,
        *,
        state: AgentState,
        result: AgentResult,
        started_at: float,
    ) -> dict:

        latency_ms = (
            perf_counter() - started_at
        ) * 1000

        execution_step = AgentExecutionStep(
            step_number=state["step_count"] + 1,
            agent_name=self.name,
            action="agent_execution",
            status=(
                "failed"
                if result.errors
                else "completed"
            ),
            latency_ms=latency_ms,
            timestamp=datetime.now(UTC).isoformat(),
        )

        return {
            "current_agent": self.name,
            "next_agent": "supervisor",
            "messages": [
                AIMessage(
                    content=result.content,
                    name=self.name,
                )
            ],
            "visited_agents": [self.name],
            "tool_results": result.tool_results,
            "execution_steps": [execution_step],
            "errors": result.errors,
            "step_count": 1,
            "total_prompt_tokens": result.prompt_tokens,
            "total_completion_tokens": result.completion_tokens,
            "total_cost_microusd": result.cost_microusd,
            "unknown_cost_calls": result.unknown_cost_calls,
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


class SpecializedAgent(BaseAgent):
    def process(self, state: AgentState) -> str:
        raise RuntimeError(
            "Specialized agents require async execution"
        )

    @abstractmethod
    async def aprocess(
        self,
        state: AgentState,
    ) -> AgentResult:
        raise NotImplementedError

    async def analyze(
        self,
        *,
        state: AgentState,
        instructions: str,
        tools: tuple[
            tuple[str, dict[str, object]], ...
        ] = (),
    ) -> AgentResult:

        results: list[ToolExecutionResult] = []
        errors: list[AgentError] = []

        for tool_name, arguments in tools:
            result = await self.execute_tool(
                state=state,
                tool_name=tool_name,
                arguments=arguments,
            )

            results.append(result)

            if not result["success"]:
                errors.append(
                    self.build_error(
                        error_type="ToolExecutionFailure",
                        message=(
                            f"{tool_name}: "
                            f"{result['error']}"
                        ),
                    )
                )

        if tools and not any(
            result["success"] for result in results
        ):
            return AgentResult(
                content=(
                    f"{self.name}: Required data is "
                    "unavailable. Analysis could not "
                    "be completed."
                ),
                tool_results=results,
                errors=errors,
            )

        try:
            response = await agent_llm.generate(
                state=state,
                instructions=instructions,
                tool_results=results,
            )

        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Agent generation failed: %s",
                type(exc).__name__,
            )

            errors.append(
                self.build_error(
                    error_type=type(exc).__name__,
                    message="LLM generation failed",
                )
            )

            return AgentResult(
                content=(
                    f"{self.name}: Data collection "
                    "finished, but AI analysis failed."
                ),
                tool_results=results,
                errors=errors,
            )

        return AgentResult(
            content=response.content,
            tool_results=results,
            errors=errors,
            prompt_tokens=(
                0
                if response.cache_hit
                else response.usage.prompt_tokens
            ),
            completion_tokens=(
                0
                if response.cache_hit
                else response.usage.completion_tokens
            ),
            cost_microusd=(
                0
                if response.cache_hit
                else cost_to_microusd(
                    response.estimated_cost_usd
                )
            ),
            unknown_cost_calls=int(
                not response.cache_hit
                and response.estimated_cost_usd is None
            ),
        )