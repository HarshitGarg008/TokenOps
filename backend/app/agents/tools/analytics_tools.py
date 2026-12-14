from datetime import UTC, datetime
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.agents.state import AgentName
from app.agents.tools.anomaly_utils import detect_spikes
from app.agents.tools.base import BaseTool, ToolContext
from app.db.session import AsyncSessionLocal
from app.services.analytics_service import analytics_service


class AnalyticsArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: int = Field(default=30, ge=1, le=365)


class AnalyticsTool(BaseTool):
    args_schema = AnalyticsArguments

    service_method: ClassVar[str]

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:

        args = AnalyticsArguments.model_validate(
            arguments.model_dump()
        )

        organization_id = UUID(context.organization_id)

        async with AsyncSessionLocal() as db:
            method = getattr(
                analytics_service,
                self.service_method,
            )

            response = await method(
                db=db,
                days=args.days,
                organization_id=organization_id,
            )

        if isinstance(response, list):
            data = [
                item.model_dump(mode="json")
                for item in response
            ]
        else:
            data = response.model_dump(mode="json")

        return {
            "days": args.days,
            "data": data,
        }


class UsageSummaryTool(AnalyticsTool):
    name = "get_usage_summary"
    description = "Retrieve organization usage and cost summary"
    service_method = "get_summary"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "cost_agent",
        "optimization_agent",
        "anomaly_agent",
    })


class CostByModelTool(AnalyticsTool):
    name = "get_cost_by_model"
    description = "Retrieve costs and usage grouped by model"
    service_method = "get_cost_by_model"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "cost_agent",
        "routing_agent",
        "optimization_agent",
    })


class CostByProviderTool(AnalyticsTool):
    name = "get_cost_by_provider"
    description = "Retrieve costs grouped by provider"
    service_method = "get_cost_by_provider"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "cost_agent",
        "routing_agent",
        "optimization_agent",
    })


class DailyUsageTool(AnalyticsTool):
    name = "get_daily_usage"
    description = "Retrieve daily usage and spending trends"
    service_method = "get_daily_usage"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "cost_agent",
        "anomaly_agent",
        "optimization_agent",
    })

    async def execute(
        self,
        arguments: BaseModel,
        context: ToolContext,
    ) -> dict[str, object]:

        result = await super().execute(
            arguments,
            context,
        )

        today = datetime.now(UTC).date().isoformat()

        rows = sorted(
            [
                row
                for row in result["data"]
                if row["date"] < today
            ],
            key=lambda row: row["date"],
        )

        costs = [
            float(row["total_cost_usd"])
            for row in rows
        ]

        requests = [
            float(row["total_requests"])
            for row in rows
        ]

        cost_spikes = detect_spikes(costs)
        request_spikes = detect_spikes(requests)

        for spike in cost_spikes:
            spike["date"] = rows[spike["index"]]["date"]

        for spike in request_spikes:
            spike["date"] = rows[spike["index"]]["date"]

        result["anomaly_analysis"] = {
            "method": "rolling_z_score",
            "threshold": 3.0,
            "observations": len(rows),
            "sufficient_data": len(rows) >= 8,
            "cost_spikes": cost_spikes,
            "request_spikes": request_spikes,
            "unknown_cost_requests": sum(
                row["unknown_cost_requests"]
                for row in rows
            ),
        }

        return result


class LatencyTool(AnalyticsTool):
    name = "get_latency"
    description = "Retrieve average and percentile latency metrics"
    service_method = "get_latency"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "routing_agent",
        "optimization_agent",
        "anomaly_agent",
    })


class TokenDistributionTool(AnalyticsTool):
    name = "get_token_distribution"
    description = "Retrieve prompt and completion token distribution"
    service_method = "get_token_distribution"

    allowed_agents: ClassVar[frozenset[AgentName]] = frozenset({
        "cost_agent",
        "optimization_agent",
    })