from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.agents.tools.base import BaseTool, ToolContext


class HealthCheckArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HealthCheckTool(BaseTool):
    name = "health_check"

    description = "Check whether the agent tool execution framework is operational"

    args_schema = HealthCheckArguments

    allowed_agents = frozenset(
        {
            "supervisor",
            "general_agent",
        }
    )

    timeout_seconds = 5.0

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        return {
            "status": "healthy",
            "service": "TokenOps Agent Tools",
            "timestamp": datetime.now(UTC).isoformat(),
        }


class CostEstimateArguments(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    prompt_tokens: int = Field(
        ge=0,
        le=100_000_000,
    )

    completion_tokens: int = Field(
        ge=0,
        le=100_000_000,
    )

    input_price_microusd_per_million: int = Field(
        ge=0,
        le=1_000_000_000,
    )

    output_price_microusd_per_million: int = Field(
        ge=0,
        le=1_000_000_000,
    )


class CostEstimateTool(BaseTool):
    name = "estimate_token_cost"

    description = (
        "Estimate LLM token cost using supplied "
        "token counts and prices per million tokens"
    )

    args_schema = CostEstimateArguments

    allowed_agents = frozenset(
        {
            "cost_agent",
            "budget_agent",
            "optimization_agent",
            "routing_agent",
        }
    )

    timeout_seconds = 5.0

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:
        if not isinstance(arguments, CostEstimateArguments):
            raise TypeError("Invalid cost estimate arguments")

        input_numerator = (
            arguments.prompt_tokens * arguments.input_price_microusd_per_million
        )

        output_numerator = (
            arguments.completion_tokens * arguments.output_price_microusd_per_million
        )

        # Round the total estimate up to a whole microdollar.
        total_cost_microusd = (
            input_numerator + output_numerator + 999_999
        ) // 1_000_000

        return {
            "prompt_tokens": arguments.prompt_tokens,
            "completion_tokens": arguments.completion_tokens,
            "total_tokens": (arguments.prompt_tokens + arguments.completion_tokens),
            "estimated_cost_microusd": total_cost_microusd,
            "is_estimate": True,
        }
