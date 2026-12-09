from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_requests: int
    successful_requests: int
    failed_requests: int

    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int

    total_cost_usd: Decimal
    average_cost_usd: Decimal | None
    average_latency_ms: float

    unknown_cost_requests: int


class ModelAnalytics(BaseModel):
    model: str
    total_requests: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_cost_usd: Decimal
    average_latency_ms: float
    unknown_cost_requests: int


class ProviderAnalytics(BaseModel):
    provider: str
    total_requests: int
    total_tokens: int
    total_cost_usd: Decimal
    unknown_cost_requests: int


class DailyUsage(BaseModel):
    date: date
    total_requests: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_cost_usd: Decimal
    unknown_cost_requests: int


class TokenDistribution(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class LatencyAnalytics(BaseModel):
    average_latency_ms: float
    min_latency_ms: float
    max_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
