import logging
from time import perf_counter

from langgraph.errors import GraphRecursionError

from app.agents.exceptions import (
    AgentExecutionLimitError,
    AgentWorkflowError,
)
from app.agents.graph_builder import AgentGraphBuilder
from app.agents.schemas import (
    AgentExecutionMetrics,
    AgentExecutionRequest,
    AgentExecutionResponse,
    AgentInput,
)
from app.agents.state import AgentState
from app.agents.tools import register_default_tools

logger = logging.getLogger(__name__)


class AgentExecutionEngine:
    def __init__(self):
        register_default_tools()
        self.graph = AgentGraphBuilder().build()

    @staticmethod
    def _build_input(
        request: AgentExecutionRequest,
        *,
        organization_id: str,
        user_id: str,
        team_id: str | None = None,
        thread_id: str | None = None,
    ) -> AgentInput:
        if not organization_id or not user_id:
            raise ValueError("Organization and user IDs are required")

        return AgentInput(
            objective=request.objective,
            organization_id=organization_id,
            user_id=user_id,
            team_id=team_id,
            thread_id=thread_id,
            max_steps=request.max_steps,
            max_retries=request.max_retries,
        )

    @staticmethod
    def _recursion_limit(max_steps: int) -> int:
        return (2 * max_steps) + 10

    @staticmethod
    def _build_response(
        state: AgentState,
        execution_latency_ms: float,
    ) -> AgentExecutionResponse:
        prompt_tokens = state["total_prompt_tokens"]
        completion_tokens = state["total_completion_tokens"]

        metrics = AgentExecutionMetrics(
            total_prompt_tokens=prompt_tokens,
            total_completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            total_cost_microusd=state["total_cost_microusd"],
            unknown_cost_calls=state["unknown_cost_calls"],
            total_node_latency_ms=state["total_node_latency_ms"],
            execution_latency_ms=execution_latency_ms,
        )

        return AgentExecutionResponse(
            run_id=state["run_id"],
            thread_id=state["thread_id"],
            organization_id=state["organization_id"],
            status=state["status"],
            objective=state["objective"],
            final_response=state["final_response"],
            visited_agents=state["visited_agents"],
            step_count=state["step_count"],
            max_steps=state["max_steps"],
            metrics=metrics,
            execution_steps=state["execution_steps"],
            errors=state["errors"],
            requires_approval=state["requires_approval"],
        )

    def execute(
        self,
        request: AgentExecutionRequest,
        *,
        organization_id: str,
        user_id: str,
        team_id: str | None = None,
        thread_id: str | None = None,
    ) -> AgentExecutionResponse:
        graph_input = self._build_input(
            request,
            organization_id=organization_id,
            user_id=user_id,
            team_id=team_id,
            thread_id=thread_id,
        )

        started_at = perf_counter()

        try:
            result = self.graph.invoke(
                graph_input,
                config={
                    "recursion_limit": self._recursion_limit(request.max_steps),
                },
            )

            latency_ms = (perf_counter() - started_at) * 1000

            return self._build_response(
                result,
                latency_ms,
            )

        except GraphRecursionError as exc:
            raise AgentExecutionLimitError(
                "Agent graph recursion limit exceeded"
            ) from exc

        except Exception as exc:
            logger.error(
                "Agent workflow failed: %s",
                type(exc).__name__,
            )

            raise AgentWorkflowError("Agent workflow execution failed") from exc

    async def aexecute(
        self,
        request: AgentExecutionRequest,
        *,
        organization_id: str,
        user_id: str,
        team_id: str | None = None,
        thread_id: str | None = None,
    ) -> AgentExecutionResponse:
        graph_input = self._build_input(
            request,
            organization_id=organization_id,
            user_id=user_id,
            team_id=team_id,
            thread_id=thread_id,
        )

        started_at = perf_counter()

        try:
            result = await self.graph.ainvoke(
                graph_input,
                config={
                    "recursion_limit": self._recursion_limit(request.max_steps),
                },
            )

            latency_ms = (perf_counter() - started_at) * 1000

            return self._build_response(
                result,
                latency_ms,
            )

        except GraphRecursionError as exc:
            raise AgentExecutionLimitError(
                "Agent graph recursion limit exceeded"
            ) from exc

        except Exception as exc:
            logger.error(
                "Agent workflow failed: %s",
                type(exc).__name__,
            )

            raise AgentWorkflowError("Agent workflow execution failed") from exc


agent_execution_engine = AgentExecutionEngine()
