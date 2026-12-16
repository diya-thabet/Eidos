"""Sign in through a provider as a browser does: open the login address, then the callback."""

from urllib.parse import parse_qs, urlsplit

from httpx import AsyncClient, Response


async def start(client: AsyncClient, login_path: str) -> str:
    """Open the login address and return the ``state`` sent to the provider."""
    started = await client.get(login_path)
    return parse_qs(urlsplit(started.headers["location"]).query)["state"][0]


def callback_of(login_path: str) -> str:
    return login_path.removesuffix("login") + "callback"


async def sign_in(client: AsyncClient, login_path: str, code: str) -> Response:
    state = await start(client, login_path)
    return await client.get(callback_of(login_path), params={"code": code, "state": state})
