"""
A provider's answer is accepted only in the browser that started the sign-in.

Without this, a link carrying an attacker's ``code`` signs the person who opens it into
the attacker's account.
"""

from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.auth.github_oauth import GitHubUser
from eidos.auth.google_oauth import GoogleUser
from eidos.core.config import Settings
from eidos.main import app
from eidos.storage.database import get_db
from tests import oauth_flow
from tests.conftest import create_tables, drop_tables, override_get_db

app.dependency_overrides[get_db] = override_get_db


@dataclass
class Provider:
    login_path: str
    cookie: str
    exchange: AsyncMock


@pytest.fixture
def configured() -> Iterator[object]:
    with patch("eidos.api.auth.settings") as settings:
        settings.github_client_id = "github-id"
        settings.google_client_id = "google-id"
        settings.github_redirect_uri = "http://localhost:8000/auth/callback"
        settings.google_redirect_uri = "http://localhost:8000/auth/google/callback"
        yield settings


def _answering(call: str, value: object):
    """Stand in for one request to a provider."""
    return patch(f"eidos.api.auth.{call}", new_callable=AsyncMock, return_value=value)


@pytest.fixture(params=["github", "google"])
def provider(request: pytest.FixtureRequest, configured: object) -> Iterator[Provider]:
    github = GitHubUser(id=1, login="octo", name="Octo", email="o@test.com", avatar_url="a")
    google = GoogleUser(id="1", email="g@test.com", name="G", picture="p", verified_email=True)
    with (
        _answering("exchange_code", "t") as gh_exchange,
        _answering("fetch_github_user", github),
        _answering("exchange_google_code", "t") as go_exchange,
        _answering("fetch_google_user", google),
    ):
        providers = {
            "github": Provider("/auth/login", "eidos_oauth_state_github", gh_exchange),
            "google": Provider("/auth/google/login", "eidos_oauth_state_google", go_exchange),
        }
        yield providers[request.param]


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await create_tables()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await drop_tables()


async def _come_back(client: AsyncClient, provider: Provider, state: str):
    callback = oauth_flow.callback_of(provider.login_path)
    return await client.get(callback, params={"code": "c", "state": state})


def _assert_refused(response, provider: Provider) -> None:
    assert response.status_code == 400
    assert "Start again" in response.json()["detail"]
    provider.exchange.assert_not_awaited()  # the provider is never asked about a forged answer


@pytest.mark.asyncio
async def test_login_gives_the_browser_the_state_it_sends(client, provider):
    started = await client.get(provider.login_path)

    header = started.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=lax" in header and "max-age=600" in header
    assert "secure" not in header  # the configured callback is plain http
    assert started.cookies[provider.cookie] in started.headers["location"]


@pytest.mark.asyncio
async def test_cookie_is_secure_when_the_callback_is_https(client, provider, configured):
    configured.github_redirect_uri = "https://eidos.example.com/auth/callback"
    configured.google_redirect_uri = "https://eidos.example.com/auth/google/callback"

    started = await client.get(provider.login_path)

    assert "secure" in started.headers["set-cookie"].lower()


@pytest.mark.asyncio
async def test_the_browser_that_started_is_signed_in_once(client, provider):
    state = await oauth_flow.start(client, provider.login_path)

    first = await _come_back(client, provider, state)
    second = await _come_back(client, provider, state)

    assert first.status_code == 200
    assert second.status_code == 400
    provider.exchange.assert_awaited_once()


@pytest.mark.asyncio
async def test_a_browser_that_did_not_start_is_refused(client, provider):
    state = await oauth_flow.start(client, provider.login_path)
    client.cookies.clear()

    _assert_refused(await _come_back(client, provider, state), provider)


@pytest.mark.parametrize("forged", ["someone-elses-state", "", "é"])
@pytest.mark.asyncio
async def test_a_different_state_is_refused(client, provider, forged):
    await oauth_flow.start(client, provider.login_path)

    _assert_refused(await _come_back(client, provider, forged), provider)


@pytest.mark.asyncio
async def test_empty_state_and_empty_cookie_do_not_match(client, provider):
    client.cookies.set(provider.cookie, "")

    _assert_refused(await _come_back(client, provider, ""), provider)


@pytest.mark.asyncio
async def test_a_state_from_the_other_provider_is_refused(client, provider):
    other = "/auth/google/login" if provider.login_path == "/auth/login" else "/auth/login"
    state = await oauth_flow.start(client, other)

    _assert_refused(await _come_back(client, provider, state), provider)


@pytest.mark.parametrize(
    ("setting", "path"),
    [
        ("github_redirect_uri", "/auth/github/callback"),
        ("google_redirect_uri", "/auth/google/callback"),
    ],
)
def test_a_provider_sends_the_browser_back_to_the_web_app(setting: str, path: str) -> None:
    # the web app turns the answer into its cookie; the API alone would show the token as text
    assert Settings.model_fields[setting].default == f"http://localhost:3000{path}"
