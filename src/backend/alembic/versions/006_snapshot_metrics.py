"""What the rules measured on a snapshot, so that they run once.

Revision ID: 006_metrics
Revises: 005_meaning
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "006_metrics"
down_revision: str | None = "005_meaning"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "snapshot_metrics",
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("engine", sa.String(length=64), nullable=False),
        sa.Column("metrics_json", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("snapshot_id"),
    )


def downgrade() -> None:
    op.drop_table("snapshot_metrics")
