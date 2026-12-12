import logging
import sys
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI

from eidos.api import admin as admin_api
from eidos.api import analysis as analysis_api
from eidos.api import audit as audit_api
from eidos.api import auth as auth_api
from eidos.api import blame as blame_api
from eidos.api import bulk as bulk_api
from eidos.api import call_cycles as call_cycles_api
from eidos.api import clones as clones_api
from eidos.api import coupling as coupling_api
from eidos.api import coverage as coverage_api
from eidos.api import dead_code as dead_code_api
from eidos.api import deps as deps_api
from eidos.api import diagrams as diagrams_api
from eidos.api import docgen as docgen_api
from eidos.api import evaluations as eval_api
from eidos.api import exports as exports_api
from eidos.api import health_score as health_score_api
from eidos.api import incremental_health as incremental_health_api
from eidos.api import indexing as indexing_api
from eidos.api import llm_providers as llm_providers_api
from eidos.api import permissions as permissions_api
from eidos.api import portable as portable_api
from eidos.api import quality_gates as quality_gates_api
from eidos.api import reasoning as reasoning_api
from eidos.api import repos
from eidos.api import reviews as reviews_api
from eidos.api import sbom as sbom_api
from eidos.api import search as search_api
from eidos.api import tags as tags_api
from eidos.api import teams as teams_api
from eidos.api import trends as trends_api
from eidos.api import webhooks as webhook_api
from eidos.api.metrics import MetricsMiddleware
from eidos.api.metrics import router as metrics_router
from eidos.auth.access import guard_repo_path
from eidos.auth.dependencies import require_role
from eidos.core.config import settings
from eidos.core.middleware import install_middleware
from eidos.storage.database import engine
from eidos.storage.models import Base


def _configure_logging() -> None:
    """Set up logging: JSON in client mode, text in internal mode."""
    if settings.edition == "client":
        try:
            from pythonjsonlogger.json import JsonFormatter

            handler = logging.StreamHandler()
            handler.setFormatter(
                JsonFormatter(
                    fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
                    rename_fields={"asctime": "timestamp", "levelname": "level"},
                )
            )
            logging.root.handlers = [handler]
            logging.root.setLevel(logging.INFO)
        except ImportError:
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s %(name)s %(levelname)s %(message)s",
            )
    else:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(name)s %(levelname)s %(message)s",
        )


_configure_logging()

# Suppress harmless Windows asyncio ConnectionResetError noise from CORS preflight
if sys.platform == "win32":
    _asyncio_logger = logging.getLogger("asyncio")
    _asyncio_logger.setLevel(logging.CRITICAL)


def _sqlite_add_missing_columns(connection: Any) -> None:
    """Add columns to existing SQLite tables that create_all won't ALTER."""
    from sqlalchemy import text

    try:
        result = connection.execute(text("PRAGMA table_info(symbols)"))
        cols = {row[1] for row in result.fetchall()}
        if "source_code" not in cols:
            connection.execute(text("ALTER TABLE symbols ADD COLUMN source_code TEXT DEFAULT ''"))
        if "authors_json" not in cols:
            connection.execute(text("ALTER TABLE symbols ADD COLUMN authors_json TEXT DEFAULT ''"))

        result = connection.execute(text("PRAGMA table_info(repo_snapshots)"))
        snap_cols = {row[1] for row in result.fetchall()}
        if "commit_count" not in snap_cols:
            connection.execute(
                text("ALTER TABLE repo_snapshots ADD COLUMN commit_count INTEGER DEFAULT 0")
            )

        # Ensure users table has password_hash and auth_provider columns
        result = connection.execute(text("PRAGMA table_info(users)"))
        user_cols = {row[1] for row in result.fetchall()}
        if "password_hash" not in user_cols:
            connection.execute(text("ALTER TABLE users ADD COLUMN password_hash TEXT DEFAULT ''"))
        if "auth_provider" not in user_cols:
            connection.execute(
                text("ALTER TABLE users ADD COLUMN auth_provider TEXT DEFAULT 'github'")
            )
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    logger = logging.getLogger(__name__)
    settings.check_secure()
    try:
        if settings.in_memory_db or settings.database_url.startswith("sqlite"):
            # SQLite (tests/dev): use create_all since Alembic doesn't support async SQLite well
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
                # Ensure new columns are added to existing tables (create_all won't ALTER)
                await conn.run_sync(_sqlite_add_missing_columns)
        else:
            # PostgreSQL (production): run Alembic migrations
            from alembic.config import Config

            alembic_cfg = Config("alembic.ini")
            alembic_cfg.set_main_option("sqlalchemy.url", settings.database_url)
            await _run_alembic_upgrade(alembic_cfg)
            logger.info("Alembic migrations applied successfully")
    except Exception:
        logger.warning("Could not run migrations on startup; falling back to create_all")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception:
            logger.warning("create_all also failed; DB may be unavailable")
    yield
    try:
        await engine.dispose()
    except Exception:
        pass


async def _run_alembic_upgrade(alembic_cfg: Any) -> None:
    """Run Alembic upgrade in a thread (Alembic is sync)."""
    import asyncio

    from alembic import command

    await asyncio.to_thread(command.upgrade, alembic_cfg, "head")


tags_metadata = [
    {"name": "repos", "description": "Register, update, delete, status, ingest"},
    {"name": "analysis", "description": "Symbols, edges, call graphs, overviews, health"},
    {"name": "search", "description": "Full-text search, snapshot comparison, JSON export"},
    {"name": "reasoning", "description": "Ask questions about the codebase in natural language"},
    {"name": "reviews", "description": "PR review: submit a diff, get behavioral risk analysis"},
    {"name": "docs", "description": "Auto-generate documentation with file/line citations"},
    {"name": "evaluations", "description": "Guardrails: evaluate output quality and safety"},
    {"name": "diagrams", "description": "Mermaid class and module diagrams"},
    {"name": "trends", "description": "Track code health scores across snapshots"},
    {"name": "portable", "description": "Export/import snapshots as compact .eidos files"},
    {"name": "indexing", "description": "Summarization and vector indexing pipeline"},
    {"name": "webhooks", "description": "GitHub, GitLab, and generic push webhooks"},
    {"name": "auth", "description": "OAuth login (GitHub, Google), JWT tokens, API keys"},
    {"name": "admin", "description": "User management, roles, plans, usage metering"},
]

app = FastAPI(
    title="Eidos - Code Intelligence Platform",
    version=settings.version,
    description=(
        "Analyzes codebases across 8 languages, auto-generates documentation, "
        "reviews PRs for behavioral risks, and answers questions about your code."
    ),
    openapi_tags=tags_metadata,
    lifespan=lifespan,
    dependencies=[Depends(guard_repo_path)],
)

# Install production middleware stack (CORS, rate limiting, logging, error handling, request IDs)
install_middleware(app)

app.include_router(auth_api.router, prefix="/auth", tags=["auth"])
app.include_router(repos.router, prefix="/repos", tags=["repos"])
app.include_router(analysis_api.router, prefix="/repos", tags=["analysis"])
app.include_router(indexing_api.router, prefix="/repos", tags=["indexing"])
app.include_router(reasoning_api.router, prefix="/repos", tags=["reasoning"])
app.include_router(reviews_api.router, prefix="/repos", tags=["reviews"])
app.include_router(docgen_api.router, prefix="/repos", tags=["docs"])
app.include_router(eval_api.router, prefix="/repos", tags=["evaluations"])
app.include_router(search_api.router, prefix="/repos", tags=["search"])
app.include_router(diagrams_api.router, prefix="/repos", tags=["diagrams"])
app.include_router(trends_api.router, prefix="/repos", tags=["trends"])
app.include_router(portable_api.router, prefix="/repos", tags=["portable"])
app.include_router(deps_api.router, prefix="/repos", tags=["dependencies"])
app.include_router(blame_api.router, prefix="/repos", tags=["blame"])
app.include_router(call_cycles_api.router, prefix="/repos", tags=["call-cycles"])
app.include_router(dead_code_api.router, prefix="/repos", tags=["dead-code"])
app.include_router(clones_api.router, prefix="/repos", tags=["clones"])
app.include_router(coupling_api.router, prefix="/repos", tags=["coupling"])
app.include_router(coverage_api.router, prefix="/repos", tags=["coverage"])
app.include_router(exports_api.router, prefix="/repos", tags=["exports"])
app.include_router(quality_gates_api.router, prefix="/repos", tags=["quality-gates"])
app.include_router(audit_api.router, tags=["audit"])
app.include_router(tags_api.router, prefix="/repos", tags=["tags"])
app.include_router(bulk_api.router, prefix="/repos", tags=["bulk"])
app.include_router(health_score_api.router, prefix="/repos", tags=["health-score"])
app.include_router(sbom_api.router, prefix="/repos", tags=["sbom"])
app.include_router(incremental_health_api.router, prefix="/repos", tags=["incremental-health"])
app.include_router(permissions_api.router, prefix="/repos", tags=["permissions"])
app.include_router(teams_api.router, prefix="/teams", tags=["teams"])
app.include_router(webhook_api.router, tags=["webhooks"])
app.include_router(admin_api.router, prefix="/admin", tags=["admin"])
app.include_router(llm_providers_api.router, prefix="/admin", tags=["llm"])
app.include_router(metrics_router, tags=["monitoring"])
app.add_middleware(MetricsMiddleware)


@app.get("/health")
async def health() -> Any:
    """Shallow health check -- always returns ok if the process is alive."""
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready() -> Any:
    """
    Deep readiness check.

    Verifies connectivity to PostgreSQL (or whichever DB is configured).
    Returns 503 if the database is unreachable.
    """
    from sqlalchemy import text

    from eidos.storage.database import async_session

    checks: dict[str, str] = {}

    # Database
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {type(exc).__name__}"

    all_ok = all(v == "ok" for v in checks.values())
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={"status": "ready" if all_ok else "degraded", "checks": checks},
    )


@app.get("/version")
async def version() -> Any:
    return {
        "version": settings.version,
        "edition": settings.edition,
    }


@app.get("/settings", dependencies=[Depends(require_role("superadmin"))])
async def get_settings() -> Any:
    """Return all configurable settings (secrets are masked)."""
    return {
        "connection": {
            "database_url": _mask(settings.database_url),
            "redis_url": settings.redis_url,
            "qdrant_url": settings.qdrant_url,
            "repos_data_dir": settings.repos_data_dir,
        },
        "llm": {
            "llm_base_url": settings.llm_base_url,
            "llm_api_key": _mask(settings.llm_api_key),
            "llm_model": settings.llm_model,
            "llm_temperature": settings.llm_temperature,
            "llm_max_tokens": settings.llm_max_tokens,
            "llm_timeout": settings.llm_timeout,
            "openai_api_key": _mask(settings.openai_api_key),
        },
        "auth": {
            "auth_enabled": settings.auth_enabled,
            "secret_key": _mask(settings.secret_key),
            "jwt_expire_seconds": settings.jwt_expire_seconds,
            "github_client_id": settings.github_client_id,
            "github_client_secret": _mask(settings.github_client_secret),
            "github_redirect_uri": settings.github_redirect_uri,
            "google_client_id": settings.google_client_id,
            "google_client_secret": _mask(settings.google_client_secret),
            "google_redirect_uri": settings.google_redirect_uri,
            "superadmin_email": settings.superadmin_email,
        },
        "system": {
            "edition": settings.edition,
            "version": settings.version,
            "demo_mode": settings.demo_mode,
            "in_memory_db": settings.in_memory_db,
            "db_pool_size": settings.db_pool_size,
            "db_max_overflow": settings.db_max_overflow,
            "db_echo": settings.db_echo,
            "delete_clones_after_indexing": settings.delete_clones_after_indexing,
            "cors_origins": settings.cors_origins,
        },
        "limits": {
            "rate_limit_enabled": settings.rate_limit_enabled,
            "rate_limit_per_second": settings.rate_limit_per_second,
            "rate_limit_burst": settings.rate_limit_burst,
        },
        "webhooks": {
            "webhook_secret": _mask(settings.webhook_secret),
        },
    }


@app.patch("/settings", dependencies=[Depends(require_role("superadmin"))])
async def update_settings(body: dict[str, Any]) -> Any:
    """Update runtime settings. Only specific fields are mutable."""
    mutable = {
        "llm_base_url",
        "llm_api_key",
        "llm_model",
        "llm_temperature",
        "llm_max_tokens",
        "llm_timeout",
        "openai_api_key",
        "auth_enabled",
        "jwt_expire_seconds",
        "github_client_id",
        "github_client_secret",
        "github_redirect_uri",
        "google_client_id",
        "google_client_secret",
        "google_redirect_uri",
        "superadmin_email",
        "rate_limit_enabled",
        "rate_limit_per_second",
        "rate_limit_burst",
        "cors_origins",
        "webhook_secret",
        "repos_data_dir",
        "delete_clones_after_indexing",
        "db_echo",
        "qdrant_url",
        "redis_url",
    }
    updated = []
    for key, val in body.items():
        if key in mutable and hasattr(settings, key):
            setattr(settings, key, val)
            updated.append(key)
    return {"updated": updated, "count": len(updated)}


def _mask(val: str) -> str:
    """Mask secrets for display."""
    if not val:
        return ""
    if len(val) <= 8:
        return "****"
    return val[:4] + "****" + val[-4:]
