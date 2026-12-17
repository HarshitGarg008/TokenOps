"""add evaluation runs table

Revision ID: 998ba5fba628
Revises: b9c7a245ad5f
Create Date: 2026-12-15 23:56:21.987734

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "998ba5fba628"
down_revision: str | Sequence[str] | None = "b9c7a245ad5f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "evaluation_runs",
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            nullable=True,
        ),
        sa.Column(
            "category",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "model",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "dataset_version",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "summary",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "results",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_evaluation_runs_organization_id"),
        "evaluation_runs",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(
        op.f("ix_evaluation_runs_organization_id"),
        table_name="evaluation_runs",
    )

    op.drop_table("evaluation_runs")
