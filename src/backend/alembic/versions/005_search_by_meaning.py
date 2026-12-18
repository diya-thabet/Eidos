"""Vectors for search by meaning.

Revision ID: 005_meaning
Revises: 004_queue
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "005_meaning"
down_revision: str | None = "004_queue"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VECTOR_SIZE = 768


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column(
        "repo_snapshots", sa.Column("semantic_model", sa.String(length=128), nullable=True)
    )
    op.execute(
        "CREATE TABLE symbol_embeddings ("
        "symbol_id INTEGER PRIMARY KEY REFERENCES symbols (id) ON DELETE CASCADE, "
        "snapshot_id VARCHAR(24) NOT NULL REFERENCES repo_snapshots (id) ON DELETE CASCADE, "
        "model VARCHAR(128) NOT NULL, "
        f"embedding vector({VECTOR_SIZE}) NOT NULL)"
    )
    op.create_index(
        "ix_symbol_embeddings_snapshot_model", "symbol_embeddings", ["snapshot_id", "model"]
    )


def downgrade() -> None:
    op.drop_table("symbol_embeddings")
    op.drop_column("repo_snapshots", "semantic_model")
