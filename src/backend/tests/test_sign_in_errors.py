"""A failed sign-in says that it failed, not what went wrong inside the server."""

from __future__ import annotations

import logging

import pytest
from fastapi import HTTPException

from eidos.api.auth import _ask_provider


async def test_the_reason_is_logged_and_not_shown(caplog: pytest.LogCaptureFixture) -> None:
    async def fails() -> str:
        raise RuntimeError("connect to 10.0.0.7:3128 refused, client_secret=hunter2")

    with caplog.at_level(logging.WARNING), pytest.raises(HTTPException) as raised:
        await _ask_provider(fails(), "GitHub sign-in failed")

    assert (raised.value.status_code, raised.value.detail) == (400, "GitHub sign-in failed")
    assert "10.0.0.7" in caplog.text
