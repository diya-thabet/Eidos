"""
Ties a sign-in with a provider to the browser that started it (the OAuth ``state`` check).

The login address puts a random value in a cookie and sends the same value to the provider.
The callback accepts the provider's answer only when the two match, so nobody else's link can sign
a person in.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import HTTPException, Request, Response
from fastapi.responses import RedirectResponse

_LIFETIME_SECONDS = 600
_REFUSED = "Sign-in expired or was not started in this browser. Start again from the sign-in page."


def _cookie_name(provider: str) -> str:
    return f"eidos_oauth_state_{provider}"


def redirect_to_provider(
    provider: str, authorize_url: Callable[[str], str], callback_url: str
) -> RedirectResponse:
    """Send the browser to the provider and give it the ``state`` to show on the way back."""
    state = secrets.token_urlsafe(32)
    response = RedirectResponse(url=authorize_url(state), status_code=302)
    response.set_cookie(
        _cookie_name(provider),
        state,
        max_age=_LIFETIME_SECONDS,
        httponly=True,
        samesite="lax",  # sent on the provider's redirect back, not on requests other sites make
        secure=str(callback_url).startswith("https://"),
    )
    return response


@dataclass
class ProviderAnswer:
    """What the callback received; declare it with ``Depends(provider_answer)``."""

    request: Request
    response: Response
    state: str

    def require_same_browser(self, provider: str) -> None:
        """Refuse an answer this browser did not ask for, and let each ``state`` be used once."""
        name = _cookie_name(provider)
        expected = self.request.cookies.get(name, "")
        if not expected or not secrets.compare_digest(expected.encode(), self.state.encode()):
            raise HTTPException(status_code=400, detail=_REFUSED)
        self.response.delete_cookie(name)


def provider_answer(request: Request, response: Response, state: str = "") -> ProviderAnswer:
    return ProviderAnswer(request, response, state)
