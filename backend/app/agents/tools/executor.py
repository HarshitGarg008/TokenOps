import asyncio
import json
import logging
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from langsmith import trace
from pydantic import ValidationError

from app.agents.state import ToolExecutionResult
from app.agents.tools.base import ToolContext
from app.agents.tools.exceptions import (
    ToolApprovalRequiredError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolPermissionError,
    ToolTimeoutError,
    ToolValidationError,
)
from app.agents.tools.registry import (
    ToolRegistry,
    tool_registry,
)
from app.observability.instrumentation import observe

logger = logging.getLogger(__name__)


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    @staticmethod
    def _build_result(
        *,
        execution_id: str,
        tool_name: str,
        context: ToolContext,
        success: bool,
        started_at: float,
        result: dict[str, object] | None = None,
        error: str | None = None,
    ) -> ToolExecutionResult:
        return ToolExecutionResult(
            execution_id=execution_id,
            tool_name=tool_name,
            agent_name=context.agent_name,
            success=success,
            result=result if result is not None else {},
            error=error,
            latency_ms=(perf_counter() - started_at) * 1000,
            timestamp=datetime.now(UTC).isoformat(),
        )

    async def _execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, object],
        context: ToolContext,
    ) -> dict[str, object]:
        tool = self.registry.get(tool_name)

        if not tool.is_allowed(context.agent_name):
            raise ToolPermissionError("Agent is not permitted to execute this tool")

        # Fail closed until human approval is implemented.
        if tool.requires_approval:
            raise ToolApprovalRequiredError("Tool requires human approval")

        try:
            validated_arguments = tool.validate_arguments(arguments)

        except ValidationError as exc:
            raise ToolValidationError("Invalid tool arguments") from exc

        try:
            async with asyncio.timeout(tool.timeout_seconds):
                result = await tool.execute(
                    validated_arguments,
                    context,
                )

        except TimeoutError as exc:
            raise ToolTimeoutError("Tool execution timed out") from exc

        if not isinstance(result, dict):
            raise ToolExecutionError("Tool must return a dictionary")

        # Ensure the result can safely enter graph state.
        try:
            json.dumps(result, allow_nan=False)

        except (TypeError, ValueError) as exc:
            raise ToolExecutionError("Tool returned a non-serializable result") from exc

        return result

    @observe("agent.tool")
    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
        context: ToolContext,
    ) -> ToolExecutionResult:
        execution_id = str(uuid4())
        started_at = perf_counter()

        with trace(
            name="tokenops.tool_execution",
            run_type="tool",
            inputs={
                "tool_name": tool_name,
                "agent_name": context.agent_name,
            },
        ) as run:
            try:
                result = await self._execute_tool(
                    tool_name,
                    arguments,
                    context,
                )

                response = self._build_result(
                    execution_id=execution_id,
                    tool_name=tool_name,
                    context=context,
                    success=True,
                    result=result,
                    started_at=started_at,
                )

            except (
                ToolNotFoundError,
                ToolPermissionError,
                ToolApprovalRequiredError,
                ToolValidationError,
                ToolTimeoutError,
                ToolExecutionError,
            ) as exc:
                response = self._build_result(
                    execution_id=execution_id,
                    tool_name=tool_name,
                    context=context,
                    success=False,
                    error=str(exc),
                    started_at=started_at,
                )

            except Exception:
                logger.exception(
                    "Tool execution failed | tool=%s | agent=%s",
                    tool_name,
                    context.agent_name,
                )

                response = self._build_result(
                    execution_id=execution_id,
                    tool_name=tool_name,
                    context=context,
                    success=False,
                    error="Unexpected tool execution failure",
                    started_at=started_at,
                )
            response["reused"] = False

            if response["success"]:
                response["arguments"] = (
                    self.registry.get(tool_name)
                    .validate_arguments(arguments)
                    .model_dump(mode="json")
                )

            if run is not None:
                run.end(
                    outputs={
                        "success": response["success"],
                        "latency_ms": response["latency_ms"],
                    }
                )

            return response


tool_executor = ToolExecutor(tool_registry)
