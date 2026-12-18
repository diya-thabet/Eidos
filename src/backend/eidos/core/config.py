import logging
import os
from pathlib import Path
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings

# Resolve the .env path relative to the src/backend/ directory so it works
# regardless of which directory uvicorn is launched from.
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent  # src/backend/
_ENV_FILE = _BACKEND_DIR / ".env"


logger = logging.getLogger(__name__)

_REMOVED_SETTINGS = ("EIDOS_IN_MEMORY_DB", "EIDOS_DEMO_MODE")


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://eidos:eidos@localhost:5432/eidos"
    repos_data_dir: str = "/data/repos"

    # Edition: "internal" (text logs, for development) or "client" (JSON logs, for production)
    edition: str = "internal"
    version: str = "0.2.0"

    # Database pool tuning
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_echo: bool = False

    # LLM provider (any OpenAI-compatible endpoint)
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 2048
    llm_timeout: int = 60

    # Authentication
    auth_enabled: bool = False  # set True to enforce auth
    secret_key: str = "change-me-in-production-32-chars!"
    jwt_expire_seconds: int = 86400  # 24h
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:3000/auth/github/callback"

    # Google OAuth
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:3000/auth/google/callback"

    # Default superadmin (seeded on first startup)
    superadmin_email: str = ""

    # Data retention
    delete_clones_after_indexing: bool = True

    # CORS
    cors_origins: list[str] = ["*"]

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_per_second: float = 10.0
    rate_limit_burst: int = 500

    # Search by meaning (ADR 0004): needs the `semantic` extra; the model downloads on first use
    semantic_search: bool = False
    semantic_model: str = "jinaai/jina-embeddings-v2-base-code"
    models_dir: str = "/data/models"

    # Webhooks
    webhook_secret: str = ""

    # Unknown names are ignored, so a setting removed in a new version does not stop the server.
    model_config = {"env_prefix": "EIDOS_", "env_file": str(_ENV_FILE), "extra": "ignore"}

    @property
    def db_driver(self) -> str:
        """Extract the dialect+driver from the database URL (e.g. 'postgresql+asyncpg')."""
        return self.database_url.split("://")[0] if "://" in self.database_url else ""

    def check_secure(self) -> None:
        """Refuse to run with sign-in enabled and the publicly known default key."""
        default_key = type(self).model_fields["secret_key"].default
        if self.auth_enabled and self.secret_key == default_key:
            raise RuntimeError("Set EIDOS_SECRET_KEY: the default key is public")

    @field_validator("database_url")
    @classmethod
    def _postgresql_only(cls, url: str) -> str:
        if not url.startswith("postgresql+asyncpg://"):
            raise ValueError("Eidos runs on PostgreSQL: use a postgresql+asyncpg:// URL")
        return url

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for name in _REMOVED_SETTINGS:
            if name in os.environ:
                logger.warning("%s was removed and is ignored: Eidos runs on PostgreSQL", name)


settings = Settings()
