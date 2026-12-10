## UUIDs support distributed request identification.
## Indexes improve analytics queries.
## Nullable costs and token counts distinguish unavailable information from zero usage.
## We won't store raw prompts or LLM responses by default, protecting user privacy.

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UsageLog(Base):
    __tablename__ = "usage_logs"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "team_id"],
            ["teams.organization_id", "teams.id"],
            name="fk_usage_logs_organization_team",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "team_id IS NULL OR organization_id IS NOT NULL",
            name="ck_usage_team_requires_organization",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        unique=True,
        nullable=False,
    )

    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey(
            "organizations.id",
            name="fk_usage_logs_organization",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    team_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        nullable=True,
        index=True,
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey(
            "users.id",
            name="fk_usage_logs_user",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    requested_model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    actual_model: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        index=True,
    )

    provider: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    prompt_tokens: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    completion_tokens: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    total_tokens: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    cost_usd: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 10),
        nullable=True,
    )

    latency_ms: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )

    error_code: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    cache_hit: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    selected_model: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    routing_reason: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
