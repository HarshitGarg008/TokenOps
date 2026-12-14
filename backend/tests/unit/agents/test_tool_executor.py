import asyncio
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from app.agents.tools import register_default_tools
from app.agents.tools.base import ToolContext
from app.agents.tools.diagnostic_tools import HealthCheckTool
from app.agents.tools.executor import ToolExecutor
from app.agents.tools.registry import ToolRegistry


@pytest.fixture
def registry():
    registry = ToolRegistry()
    register_default_tools(registry)
    return registry


@pytest.fixture
def executor(registry):
    return ToolExecutor(registry)


@pytest.fixture
def general_context():
    return ToolContext(
        organization_id="org-001",
        user_id="user-001",
        agent_name="general_agent",
        run_id="run-001",
    )


@pytest.fixture
def cost_context():
    return ToolContext(
        organization_id="org-001",
        user_id="user-001",
        agent_name="cost_agent",
        run_id="run-001",
    )


@pytest.fixture
def cost_arguments():
    return {
        "prompt_tokens": 100000,
        "completion_tokens": 50000,
        "input_price_microusd_per_million": 150000,
        "output_price_microusd_per_million": 600000,
    }


class SlowTool(HealthCheckTool):
    name = "slow_tool"
    timeout_seconds = 0.01

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        await asyncio.sleep(1)

        return {"status": "completed"}


class FailingTool(HealthCheckTool):
    name = "failing_tool"

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        raise RuntimeError("Sensitive internal error")


class ApprovalTool(HealthCheckTool):
    name = "approval_tool"
    requires_approval = True


class InvalidResultTool(HealthCheckTool):
    name = "invalid_result_tool"

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        return {"invalid": object()}


class ContextProbeTool(HealthCheckTool):
    name = "context_probe"

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        await asyncio.sleep(0)

        return {
            "organization_id": context.organization_id,
            "run_id": context.run_id,
        }


class TestToolExecutor:
    @pytest.mark.asyncio
    async def test_health_check(
        self,
        executor,
        general_context,
    ):
        result = await executor.execute(
            "health_check",
            {},
            general_context,
        )

        assert result["success"] is True
        assert result["result"]["status"] == "healthy"
        assert result["error"] is None

    @pytest.mark.asyncio
    async def test_cost_estimation(
        self,
        executor,
        cost_context,
        cost_arguments,
    ):
        result = await executor.execute(
            "estimate_token_cost",
            cost_arguments,
            cost_context,
        )

        assert result["success"] is True
        assert result["result"]["total_tokens"] == 150000

        assert result["result"]["estimated_cost_microusd"] == 45000

    @pytest.mark.asyncio
    async def test_missing_tool(
        self,
        executor,
        general_context,
    ):
        result = await executor.execute(
            "unknown_tool",
            {},
            general_context,
        )

        assert result["success"] is False
        assert "not registered" in result["error"]

    @pytest.mark.asyncio
    async def test_permission_denied(
        self,
        executor,
        cost_context,
    ):
        result = await executor.execute(
            "health_check",
            {},
            cost_context,
        )

        assert result["success"] is False
        assert "not permitted" in result["error"]

    @pytest.mark.asyncio
    async def test_permission_denial_prevents_execution(
        self,
        registry,
        executor,
        cost_context,
        monkeypatch,
    ):
        tool = registry.get("health_check")

        mock_execute = AsyncMock()

        monkeypatch.setattr(
            tool,
            "execute",
            mock_execute,
        )

        result = await executor.execute(
            "health_check",
            {},
            cost_context,
        )

        assert result["success"] is False
        mock_execute.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_missing_arguments(
        self,
        executor,
        cost_context,
    ):
        result = await executor.execute(
            "estimate_token_cost",
            {},
            cost_context,
        )

        assert result["success"] is False
        assert result["error"] == "Invalid tool arguments"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "invalid_tokens",
        [-1, "100", True, 1.5, 100000001],
    )
    async def test_invalid_token_counts(
        self,
        executor,
        cost_context,
        cost_arguments,
        invalid_tokens,
    ):
        cost_arguments["prompt_tokens"] = invalid_tokens

        result = await executor.execute(
            "estimate_token_cost",
            cost_arguments,
            cost_context,
        )

        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_zero_tokens(
        self,
        executor,
        cost_context,
        cost_arguments,
    ):
        cost_arguments["prompt_tokens"] = 0
        cost_arguments["completion_tokens"] = 0

        result = await executor.execute(
            "estimate_token_cost",
            cost_arguments,
            cost_context,
        )

        assert result["success"] is True
        assert result["result"]["estimated_cost_microusd"] == 0

    @pytest.mark.asyncio
    async def test_fractional_microdollar_rounding(
        self,
        executor,
        cost_context,
    ):
        result = await executor.execute(
            "estimate_token_cost",
            {
                "prompt_tokens": 1,
                "completion_tokens": 0,
                "input_price_microusd_per_million": 150000,
                "output_price_microusd_per_million": 0,
            },
            cost_context,
        )

        assert result["success"] is True
        assert result["result"]["estimated_cost_microusd"] == 1

    @pytest.mark.asyncio
    async def test_organization_override_rejected(
        self,
        executor,
        cost_context,
        cost_arguments,
    ):
        cost_arguments["organization_id"] = "another-org"

        result = await executor.execute(
            "estimate_token_cost",
            cost_arguments,
            cost_context,
        )

        assert result["success"] is False
        assert result["error"] == "Invalid tool arguments"

    @pytest.mark.asyncio
    async def test_timeout(
        self,
        registry,
        executor,
        general_context,
    ):
        registry.register(SlowTool())

        result = await executor.execute(
            "slow_tool",
            {},
            general_context,
        )

        assert result["success"] is False
        assert result["error"] == "Tool execution timed out"

    @pytest.mark.asyncio
    async def test_unexpected_failure(
        self,
        registry,
        executor,
        general_context,
    ):
        registry.register(FailingTool())

        result = await executor.execute(
            "failing_tool",
            {},
            general_context,
        )

        assert result["success"] is False

        assert result["error"] == "Unexpected tool execution failure"

        assert "Sensitive internal error" not in str(result)

    @pytest.mark.asyncio
    async def test_approval_required(
        self,
        registry,
        executor,
        general_context,
    ):
        registry.register(ApprovalTool())

        result = await executor.execute(
            "approval_tool",
            {},
            general_context,
        )

        assert result["success"] is False
        assert "human approval" in result["error"]

    @pytest.mark.asyncio
    async def test_non_serializable_result(
        self,
        registry,
        executor,
        general_context,
    ):
        registry.register(InvalidResultTool())

        result = await executor.execute(
            "invalid_result_tool",
            {},
            general_context,
        )

        assert result["success"] is False
        assert "non-serializable" in result["error"]

    @pytest.mark.asyncio
    async def test_execution_metrics(
        self,
        executor,
        general_context,
    ):
        result = await executor.execute(
            "health_check",
            {},
            general_context,
        )

        assert result["execution_id"]
        assert result["timestamp"]
        assert result["latency_ms"] >= 0

        assert result["agent_name"] == "general_agent"
        assert result["tool_name"] == "health_check"

    @pytest.mark.asyncio
    async def test_unique_execution_ids(
        self,
        executor,
        general_context,
    ):
        first = await executor.execute(
            "health_check",
            {},
            general_context,
        )

        second = await executor.execute(
            "health_check",
            {},
            general_context,
        )

        assert first["execution_id"] != second["execution_id"]

    @pytest.mark.asyncio
    async def test_concurrent_execution_isolation(
        self,
        registry,
        executor,
    ):
        registry.register(ContextProbeTool())

        first_context = ToolContext(
            organization_id="org-001",
            user_id="user-001",
            agent_name="general_agent",
            run_id="run-001",
        )

        second_context = ToolContext(
            organization_id="org-002",
            user_id="user-002",
            agent_name="general_agent",
            run_id="run-002",
        )

        first, second = await asyncio.gather(
            executor.execute(
                "context_probe",
                {},
                first_context,
            ),
            executor.execute(
                "context_probe",
                {},
                second_context,
            ),
        )

        assert first["success"] is True
        assert second["success"] is True

        assert first["result"]["organization_id"] == "org-001"
        assert second["result"]["organization_id"] == "org-002"

        assert first["result"]["run_id"] == "run-001"
        assert second["result"]["run_id"] == "run-002"

    @pytest.mark.asyncio
    async def test_cancellation_propagates(
        self,
        registry,
        executor,
        general_context,
    ):
        registry.register(SlowTool())

        task = asyncio.create_task(
            executor.execute(
                "slow_tool",
                {},
                general_context,
            )
        )

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    @pytest.mark.parametrize(
        "organization_id",
        ["", " "],
    )
    def test_invalid_context(self, organization_id):
        with pytest.raises(ValueError):
            ToolContext(
                organization_id=organization_id,
                user_id="user-001",
                agent_name="general_agent",
                run_id="run-001",
            )
