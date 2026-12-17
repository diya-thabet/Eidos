"""Index every foreign key.

PostgreSQL does not index them itself, so deleting a snapshot read every edge once for each of its
symbols. Building the indexes locks writes to each table while it runs.

Revision ID: 002_fk_indexes
Revises: 001_baseline
Create Date: 2026-12-17
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002_fk_indexes"
down_revision: str | None = "001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMNS = (
    ("edges", "source_symbol_id"),
    ("edges", "target_symbol_id"),
    ("quality_gate_results", "gate_id"),
    ("repo_snapshots", "repo_id"),
    ("repos", "owner_id"),
    ("symbols", "file_id"),
    ("team_repo_access", "repo_id"),
    ("user_subscriptions", "plan_id"),
    ("user_subscriptions", "user_id"),
)


def upgrade() -> None:
    for table, column in _COLUMNS:
        op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade() -> None:
    for table, column in reversed(_COLUMNS):
        op.drop_index(f"ix_{table}_{column}", table_name=table)
