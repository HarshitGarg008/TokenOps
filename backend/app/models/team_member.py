import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.permissions import TeamRole
from app.db.base import Base


class TeamMember(Base):
    __tablename__ = "team_members"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "team_id"],
            ["teams.organization_id", "teams.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "user_id"],
            [
                "organization_members.organization_id",
                "organization_members.user_id",
            ],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "role IN ('manager', 'member', 'viewer')",
            name="ck_team_member_role",
        ),
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        index=True,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default=TeamRole.MEMBER.value,
        nullable=False,
    )

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
