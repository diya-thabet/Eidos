"""Drop plans, subscriptions and usage records.

Nothing enforced a quota or wrote a usage record (decision D6). Plans and subscriptions that an
administrator entered by hand are deleted by this.

Revision ID: 003_drop_plans
Revises: 002_fk_indexes
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "003_drop_plans"
down_revision: str | None = "002_fk_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_table("usage_records")
    op.drop_table("user_subscriptions")  # before the plans it points to
    op.drop_table("plans")


def _user() -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE")


def downgrade() -> None:
    """Puts the tables back, empty."""
    op.create_table(
        "plans",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("limits", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "user_subscriptions",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("plan_id", sa.String(length=24), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], ondelete="CASCADE"),
        _user(),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("plan_id", "user_id"):
        op.create_index(f"ix_user_subscriptions_{column}", "user_subscriptions", [column])
    op.create_table(
        "usage_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=64), nullable=False),
        sa.Column("tokens_used", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        _user(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_usage_user_date", "usage_records", ["user_id", "created_at"])
