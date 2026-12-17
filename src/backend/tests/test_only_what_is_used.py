"""Eidos needs PostgreSQL and nothing else, and has no plans or quotas (decision D6)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from eidos.core.config import Settings
from eidos.main import app
from eidos.storage.models import Base

ROOT = Path(__file__).parents[3]
BACKEND = ROOT / "src" / "backend"


def test_no_other_service_is_installed_or_configured() -> None:
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    wanted = {re.split(r"[<>=\[~! ]", line)[0] for line in project["project"]["dependencies"]}

    assert not wanted & {"redis", "qdrant-client"}
    assert not {"redis_url", "qdrant_url"} & set(Settings.model_fields)


def test_compose_starts_only_the_database_and_eidos() -> None:
    compose = (ROOT / "deploy" / "docker-compose.yml").read_text(encoding="utf-8")
    services = re.findall(r"^  ([a-z-]+):$", compose.split("\nvolumes:")[0], re.MULTILINE)

    assert sorted(services) == [
        "api",
        "api-internal",
        "migrate",
        "postgres",
        "web",
        "worker",
        "worker-internal",
    ]


def test_compose_up_without_a_profile_starts_the_product() -> None:
    # Compose reads this file from the folder of the Compose file
    settings = (ROOT / "deploy" / ".env").read_text(encoding="utf-8").splitlines()

    assert "COMPOSE_PROFILES=client" in settings


def test_there_are_no_plans_quotas_or_usage_records() -> None:
    assert not {"plans", "user_subscriptions", "usage_records"} & set(Base.metadata.tables)
    paths = set(app.openapi()["paths"])
    assert not {"/admin/plans", "/admin/usage", "/admin/users/{user_id}/subscription"} & paths
