from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UsageCreate(BaseModel):
    request_id: UUID
    requested_model: str
    actual_model: str | None = None
    provider: str | None = None

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None

    cost_usd: Decimal | None = None
    latency_ms: float

    status: str
    error_code: str | None = None

    organization_id: UUID | None = None
    team_id: UUID | None = None

    cache_hit: bool = False

    selected_model: str | None = None

    routing_reason: str | None = None


class UsageResponse(UsageCreate):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
