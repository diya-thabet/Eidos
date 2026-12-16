"""The web app is written against a copy of the API description. It must not go stale."""

from __future__ import annotations

import json
from pathlib import Path

from eidos.main import app

DESCRIPTION = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"


def test_the_web_apps_api_description_is_current() -> None:
    assert json.loads(DESCRIPTION.read_text(encoding="utf-8")) == app.openapi(), (
        "src/frontend/openapi.json is stale: write app.openapi() to it, then `npm run api:types`"
    )
