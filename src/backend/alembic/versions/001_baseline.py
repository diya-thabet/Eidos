"""The schema of the models on PostgreSQL.

Replaces an earlier migration that never ran. A database created before it was built from the
models: check that it matches them, then mark it with `alembic stamp head`.

Revision ID: 001_baseline
Revises:
Create Date: 2026-12-12 23:43:34.181126
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=True),
        sa.Column("user_email", sa.String(length=256), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=256), nullable=False),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=False),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_action_time", "audit_events", ["action", "timestamp"], unique=False)
    op.create_index(
        "ix_audit_resource", "audit_events", ["resource_type", "resource_id"], unique=False
    )
    op.create_index("ix_audit_user_time", "audit_events", ["user_id", "timestamp"], unique=False)
    op.create_table(
        "llm_providers",
        sa.Column("id", sa.String(length=48), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("api_key_enc", sa.Text(), nullable=False),
        sa.Column("default_model", sa.String(length=128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("max_tokens", sa.Integer(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("timeout", sa.Integer(), nullable=False),
        sa.Column("rate_limit_rpm", sa.Integer(), nullable=False),
        sa.Column("skip_tls_verify", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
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
        "teams",
        sa.Column("id", sa.String(length=48), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_by", sa.String(length=48), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=48), nullable=False),
        sa.Column("auth_provider", sa.String(length=16), nullable=False),
        sa.Column("github_id", sa.Integer(), nullable=True),
        sa.Column("github_login", sa.String(length=256), nullable=False),
        sa.Column("name", sa.String(length=512), nullable=False),
        sa.Column("email", sa.String(length=512), nullable=False),
        sa.Column("avatar_url", sa.Text(), nullable=False),
        sa.Column("github_token_enc", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("github_id"),
        sa.UniqueConstraint("github_login"),
    )
    op.create_index("ix_users_github_login", "users", ["github_login"], unique=False)
    op.create_table(
        "api_keys",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("key_hash", sa.String(length=128), nullable=False),
        sa.Column("prefix", sa.String(length=12), nullable=False),
        sa.Column("scopes", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("usage_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_api_keys_prefix", "api_keys", ["prefix"], unique=False)
    op.create_index("ix_api_keys_user", "api_keys", ["user_id"], unique=False)
    op.create_table(
        "repos",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("owner_id", sa.String(length=48), nullable=True),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("default_branch", sa.String(length=128), nullable=False),
        sa.Column("git_provider", sa.String(length=32), nullable=False),
        sa.Column("git_token_enc", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "team_members",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("team_id", sa.String(length=48), nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("team_id", "user_id", name="uq_team_user"),
    )
    op.create_index("ix_team_member_user", "team_members", ["user_id"], unique=False)
    op.create_table(
        "usage_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=64), nullable=False),
        sa.Column("tokens_used", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_usage_user_date", "usage_records", ["user_id", "created_at"], unique=False)
    op.create_table(
        "user_subscriptions",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("plan_id", sa.String(length=24), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "quality_gates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("repo_id", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("config_json", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_quality_gates_repo", "quality_gates", ["repo_id"], unique=False)
    op.create_table(
        "repo_permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("repo_id", sa.String(length=24), nullable=False),
        sa.Column("user_id", sa.String(length=48), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        sa.Column("granted_by", sa.String(length=128), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repo_id", "user_id", name="uq_repo_user_perm"),
    )
    op.create_index("ix_repo_perm_repo", "repo_permissions", ["repo_id"], unique=False)
    op.create_index("ix_repo_perm_user", "repo_permissions", ["user_id"], unique=False)
    op.create_table(
        "repo_snapshots",
        sa.Column("id", sa.String(length=24), nullable=False),
        sa.Column("repo_id", sa.String(length=24), nullable=False),
        sa.Column("commit_sha", sa.String(length=40), nullable=True),
        sa.Column("commit_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "running", "completed", "failed", name="snapshot_status"),
            nullable=False,
        ),
        sa.Column("file_count", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("progress_message", sa.String(length=256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "team_repo_access",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("team_id", sa.String(length=48), nullable=False),
        sa.Column("repo_id", sa.String(length=24), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        sa.Column("granted_by", sa.String(length=128), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("team_id", "repo_id", name="uq_team_repo"),
    )
    op.create_index("ix_team_repo_team", "team_repo_access", ["team_id"], unique=False)
    op.create_table(
        "coverage_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("overall_percent", sa.Double(), nullable=False),
        sa.Column("branch_percent", sa.Double(), nullable=False),
        sa.Column("covered_lines", sa.Integer(), nullable=False),
        sa.Column("missing_lines", sa.Integer(), nullable=False),
        sa.Column("num_statements", sa.Integer(), nullable=False),
        sa.Column("num_branches", sa.Integer(), nullable=False),
        sa.Column("covered_branches", sa.Integer(), nullable=False),
        sa.Column("file_count", sa.Integer(), nullable=False),
        sa.Column("files_json", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id"),
    )
    op.create_index("ix_coverage_snapshot", "coverage_reports", ["snapshot_id"], unique=False)
    op.create_table(
        "dependencies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=512), nullable=False),
        sa.Column("version", sa.String(length=256), nullable=False),
        sa.Column("ecosystem", sa.String(length=32), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("is_dev", sa.Boolean(), nullable=False),
        sa.Column("is_pinned", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_deps_snapshot", "dependencies", ["snapshot_id"], unique=False)
    op.create_index(
        "ix_deps_snapshot_eco", "dependencies", ["snapshot_id", "ecosystem"], unique=False
    )
    op.create_table(
        "evaluations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("scope", sa.String(length=64), nullable=False),
        sa.Column("overall_score", sa.Double(), nullable=False),
        sa.Column("overall_severity", sa.String(length=16), nullable=False),
        sa.Column("checks_json", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evaluations_snapshot", "evaluations", ["snapshot_id"], unique=False)
    op.create_table(
        "files",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=32), nullable=True),
        sa.Column("hash", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_files_snapshot_path", "files", ["snapshot_id", "path"], unique=False)
    op.create_table(
        "generated_docs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("doc_type", sa.String(length=32), nullable=False),
        sa.Column("scope_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("markdown", sa.Text(), nullable=False),
        sa.Column("llm_narrative", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_generated_docs_snapshot", "generated_docs", ["snapshot_id"], unique=False)
    op.create_index(
        "ix_generated_docs_snapshot_type",
        "generated_docs",
        ["snapshot_id", "doc_type"],
        unique=False,
    )
    op.create_table(
        "health_findings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("symbol_fq_name", sa.Text(), nullable=False),
        sa.Column("rule_id", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("line", sa.Integer(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_health_findings_fingerprint",
        "health_findings",
        ["snapshot_id", "fingerprint"],
        unique=False,
    )
    op.create_index("ix_health_findings_snapshot", "health_findings", ["snapshot_id"], unique=False)
    op.create_table(
        "health_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("overall", sa.Double(), nullable=False),
        sa.Column("grade", sa.String(length=2), nullable=False),
        sa.Column("category_scores_json", sa.Text(), nullable=False),
        sa.Column("total_findings", sa.Integer(), nullable=False),
        sa.Column("error_count", sa.Integer(), nullable=False),
        sa.Column("warning_count", sa.Integer(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id"),
    )
    op.create_index("ix_health_scores_snapshot", "health_scores", ["snapshot_id"], unique=False)
    op.create_table(
        "quality_gate_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("gate_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("violations_json", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["gate_id"], ["quality_gates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_gate_results_snapshot", "quality_gate_results", ["snapshot_id", "gate_id"], unique=False
    )
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("diff_summary", sa.Text(), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("report_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reviews_snapshot", "reviews", ["snapshot_id"], unique=False)
    op.create_table(
        "snapshot_tags",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("tag", sa.String(length=128), nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id", "tag", name="uq_snapshot_tag"),
    )
    op.create_index("ix_snapshot_tags_tag", "snapshot_tags", ["tag"], unique=False)
    op.create_table(
        "summaries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("scope_type", sa.String(length=32), nullable=False),
        sa.Column("scope_id", sa.Text(), nullable=False),
        sa.Column("summary_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_summaries_snapshot_id_scope_id", "summaries", ["snapshot_id", "scope_id"], unique=False
    )
    op.create_index(
        "ix_summaries_snapshot_scope", "summaries", ["snapshot_id", "scope_type"], unique=False
    )
    op.create_table(
        "symbol_notes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("symbol_fq_name", sa.Text(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("author", sa.String(length=256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_symbol_notes_snapshot_fq",
        "symbol_notes",
        ["snapshot_id", "symbol_fq_name"],
        unique=False,
    )
    op.create_table(
        "symbols",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("file_id", sa.Integer(), nullable=True),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=512), nullable=False),
        sa.Column("fq_name", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False),
        sa.Column("end_line", sa.Integer(), nullable=False),
        sa.Column("namespace", sa.Text(), nullable=False),
        sa.Column("parent_fq_name", sa.Text(), nullable=True),
        sa.Column("signature", sa.Text(), nullable=False),
        sa.Column("modifiers", sa.Text(), nullable=False),
        sa.Column("return_type", sa.String(length=256), nullable=False),
        sa.Column("source_code", sa.Text(), server_default="", nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("cyclomatic_complexity", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cognitive_complexity", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_author", sa.String(length=256), server_default="", nullable=False),
        sa.Column("last_modified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("author_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("commit_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("authors_json", sa.Text(), server_default="", nullable=False),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_symbols_snapshot_file", "symbols", ["snapshot_id", "file_path"], unique=False
    )
    op.create_index("ix_symbols_snapshot_fq", "symbols", ["snapshot_id", "fq_name"], unique=False)
    op.create_index("ix_symbols_snapshot_kind", "symbols", ["snapshot_id", "kind"], unique=False)
    op.create_table(
        "edges",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.String(length=24), nullable=False),
        sa.Column("source_symbol_id", sa.Integer(), nullable=True),
        sa.Column("target_symbol_id", sa.Integer(), nullable=True),
        sa.Column("source_fq_name", sa.Text(), nullable=False),
        sa.Column("target_fq_name", sa.Text(), nullable=False),
        sa.Column("edge_type", sa.String(length=32), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("line", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repo_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_symbol_id"], ["symbols.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_symbol_id"], ["symbols.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_edges_snapshot_source", "edges", ["snapshot_id", "source_fq_name"], unique=False
    )
    op.create_index(
        "ix_edges_snapshot_target", "edges", ["snapshot_id", "target_fq_name"], unique=False
    )
    op.create_index("ix_edges_snapshot_type", "edges", ["snapshot_id", "edge_type"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_edges_snapshot_type", table_name="edges")
    op.drop_index("ix_edges_snapshot_target", table_name="edges")
    op.drop_index("ix_edges_snapshot_source", table_name="edges")
    op.drop_table("edges")
    op.drop_index("ix_symbols_snapshot_kind", table_name="symbols")
    op.drop_index("ix_symbols_snapshot_fq", table_name="symbols")
    op.drop_index("ix_symbols_snapshot_file", table_name="symbols")
    op.drop_table("symbols")
    op.drop_index("ix_symbol_notes_snapshot_fq", table_name="symbol_notes")
    op.drop_table("symbol_notes")
    op.drop_index("ix_summaries_snapshot_scope", table_name="summaries")
    op.drop_index("ix_summaries_snapshot_id_scope_id", table_name="summaries")
    op.drop_table("summaries")
    op.drop_index("ix_snapshot_tags_tag", table_name="snapshot_tags")
    op.drop_table("snapshot_tags")
    op.drop_index("ix_reviews_snapshot", table_name="reviews")
    op.drop_table("reviews")
    op.drop_index("ix_gate_results_snapshot", table_name="quality_gate_results")
    op.drop_table("quality_gate_results")
    op.drop_index("ix_health_scores_snapshot", table_name="health_scores")
    op.drop_table("health_scores")
    op.drop_index("ix_health_findings_snapshot", table_name="health_findings")
    op.drop_index("ix_health_findings_fingerprint", table_name="health_findings")
    op.drop_table("health_findings")
    op.drop_index("ix_generated_docs_snapshot_type", table_name="generated_docs")
    op.drop_index("ix_generated_docs_snapshot", table_name="generated_docs")
    op.drop_table("generated_docs")
    op.drop_index("ix_files_snapshot_path", table_name="files")
    op.drop_table("files")
    op.drop_index("ix_evaluations_snapshot", table_name="evaluations")
    op.drop_table("evaluations")
    op.drop_index("ix_deps_snapshot_eco", table_name="dependencies")
    op.drop_index("ix_deps_snapshot", table_name="dependencies")
    op.drop_table("dependencies")
    op.drop_index("ix_coverage_snapshot", table_name="coverage_reports")
    op.drop_table("coverage_reports")
    op.drop_index("ix_team_repo_team", table_name="team_repo_access")
    op.drop_table("team_repo_access")
    op.drop_table("repo_snapshots")
    op.drop_index("ix_repo_perm_user", table_name="repo_permissions")
    op.drop_index("ix_repo_perm_repo", table_name="repo_permissions")
    op.drop_table("repo_permissions")
    op.drop_index("ix_quality_gates_repo", table_name="quality_gates")
    op.drop_table("quality_gates")
    op.drop_table("user_subscriptions")
    op.drop_index("ix_usage_user_date", table_name="usage_records")
    op.drop_table("usage_records")
    op.drop_index("ix_team_member_user", table_name="team_members")
    op.drop_table("team_members")
    op.drop_table("repos")
    op.drop_index("ix_api_keys_user", table_name="api_keys")
    op.drop_index("ix_api_keys_prefix", table_name="api_keys")
    op.drop_table("api_keys")
    op.drop_index("ix_users_github_login", table_name="users")
    op.drop_table("users")
    op.drop_table("teams")
    op.drop_table("plans")
    op.drop_table("llm_providers")
    op.drop_index("ix_audit_user_time", table_name="audit_events")
    op.drop_index("ix_audit_resource", table_name="audit_events")
    op.drop_index("ix_audit_action_time", table_name="audit_events")
    op.drop_table("audit_events")
    # Dropping the tables leaves the status type behind, and upgrading again would fail on it.
    sa.Enum(name="snapshot_status").drop(op.get_bind(), checkfirst=True)
