from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class BudgetUpdate(BaseModel):
    monthly_budget_usd: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=18,
        decimal_places=6,
    )

    budget_enabled: bool = False

    @model_validator(mode="after")
    def validate_budget(self):

        if self.budget_enabled and self.monthly_budget_usd is None:
            raise ValueError(
                "A monthly budget is required when budget enforcement is enabled"
            )

        return self


class BudgetResponse(BaseModel):
    organization_id: UUID

    monthly_budget_usd: Decimal | None

    budget_enabled: bool

    current_spending_usd: Decimal

    remaining_budget_usd: Decimal | None

    utilization_percentage: float | None

    warning_threshold_percentage: int = 80

    warning_triggered: bool

    budget_exhausted: bool

    unknown_cost_requests: int

    period_start: datetime

    period_end: datetime
