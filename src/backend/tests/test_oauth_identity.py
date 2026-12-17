"""An account belongs to the provider's permanent id, not to a name that can change hands."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.auth.github_oauth import GitHubUser
from eidos.auth.google_oauth import GoogleUser
from eidos.main import app
from eidos.storage.database import get_db
from tests import oauth_flow
from tests.conftest import create_tables, drop_tables, override_get_db


@pytest.fixture(autouse=True)
def configured(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    with patch("eidos.api.auth.settings") as settings:
        settings.github_client_id = "github-id"
        settings.google_client_id = "google-id"
        settings.github_redirect_uri = "http://localhost/github"
        settings.google_redirect_uri = "http://localhost/google"
        yield


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await create_tables()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await drop_tables()


async def _as_github(client: AsyncClient, github_id: int, login: str) -> dict[str, str]:
    found = GitHubUser(id=github_id, login=login, name=login, email="", avatar_url="")
    with (
        patch("eidos.api.auth.exchange_code", return_value="t"),
        patch("eidos.api.auth.fetch_github_user", return_value=found),
    ):
        response = await oauth_flow.sign_in(client, "/auth/login", "code")
    assert response.status_code == 200, response.text
    return response.json()["user"]


async def _as_google(client: AsyncClient, google_id: str, email: str) -> dict[str, str]:
    found = GoogleUser(id=google_id, email=email, name="G", picture="", verified_email=True)
    with (
        patch("eidos.api.auth.exchange_google_code", return_value="t"),
        patch("eidos.api.auth.fetch_google_user", return_value=found),
    ):
        response = await oauth_flow.sign_in(client, "/auth/google/login", "code")
    assert response.status_code == 200, response.text
    return response.json()["user"]


async def test_a_renamed_github_user_keeps_the_account(client: AsyncClient) -> None:
    before = await _as_github(client, 1, "old-name")

    after = await _as_github(client, 1, "new-name")

    assert (after["id"], after["login"]) == (before["id"], "new-name")


async def test_taking_a_given_up_name_does_not_give_its_account(client: AsyncClient) -> None:
    owner = await _as_github(client, 1, "octo")

    stranger = await _as_github(client, 2, "octo")

    assert stranger["id"] != owner["id"]
    assert stranger["login"] == "octo"
    # and the first person, back under their new name, still has their own
    assert (await _as_github(client, 1, "octo-moved"))["id"] == owner["id"]


async def test_a_reassigned_google_address_does_not_give_its_account(client: AsyncClient) -> None:
    owner = await _as_google(client, "1", "desk@example.com")

    stranger = await _as_google(client, "2", "desk@example.com")

    assert stranger["id"] != owner["id"]
    assert (await _as_google(client, "1", "moved@example.com"))["id"] == owner["id"]
