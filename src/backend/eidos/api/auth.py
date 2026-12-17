"""
Authentication API endpoints.

Provides:
- ``GET  /auth/login``            -- redirect to GitHub OAuth
- ``GET  /auth/callback``         -- handle GitHub OAuth callback
- ``GET  /auth/google/login``     -- redirect to Google OAuth
- ``GET  /auth/google/callback``  -- handle Google OAuth callback
- ``GET  /auth/me``               -- current user info
- ``POST /auth/logout``           -- invalidate session (client-side)
- ``POST /auth/api-keys``         -- create an API key for CI/CD
- ``GET  /auth/api-keys``         -- list active API keys
- ``DELETE /auth/api-keys/{id}``  -- revoke an API key
"""

from __future__ import annotations

import hashlib
import logging
import secrets
import uuid
from collections.abc import Awaitable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.auth.crypto import encrypt
from eidos.auth.dependencies import get_current_user, store_if_anonymous
from eidos.auth.github_oauth import (
    build_authorize_url,
    exchange_code,
    fetch_github_user,
)
from eidos.auth.google_oauth import (
    build_google_authorize_url,
    exchange_google_code,
    fetch_google_user,
)
from eidos.auth.oauth_state import ProviderAnswer, provider_answer, redirect_to_provider
from eidos.auth.password import hash_password, verify_password
from eidos.auth.scopes import SCOPES, validate_scopes
from eidos.auth.token_service import create_access_token
from eidos.core.config import settings
from eidos.storage.database import get_db
from eidos.storage.models import ApiKey, User, UserRole

logger = logging.getLogger(__name__)
router = APIRouter()

_Answer = TypeVar("_Answer")


# ---------------------------------------------------------------------------
# Shared by the ways of signing in
# ---------------------------------------------------------------------------


@dataclass
class _Profile:
    """A user as an OAuth provider describes them."""

    user_id: str
    provider: str
    login: str
    name: str
    email: str
    avatar_url: str
    github_id: int | None = None


def _require_provider(client_id: str, provider: str) -> None:
    if not client_id:
        raise HTTPException(status_code=501, detail=f"{provider} OAuth not configured")


async def _ask_provider(request: Awaitable[_Answer], failure: str) -> _Answer:
    try:
        return await request
    except Exception as exc:
        # the reason can name internal hosts or secrets: it is for the log only
        logger.warning("%s", failure, exc_info=True)
        raise HTTPException(status_code=400, detail=failure) from exc


async def _user_by_login(db: AsyncSession, login: str) -> User | None:
    result = await db.execute(select(User).where(User.github_login == login))
    return result.scalar_one_or_none()


async def _account_of(db: AsyncSession, profile: _Profile) -> User | None:
    """The account of this person, by the number the provider never changes or gives away."""
    if profile.github_id is None:
        return await db.get(User, profile.user_id)
    result = await db.execute(select(User).where(User.github_id == profile.github_id))
    return result.scalar_one_or_none()


async def _free_login(db: AsyncSession, login: str, owner: User | None) -> None:
    """Take the login from whoever held it before: the provider has since given it away."""
    holder = await _user_by_login(db, login)
    if holder is not None and holder is not owner:
        holder.github_login = f"{holder.github_login}#{holder.id}"
        await db.flush()  # before the new holder is saved: no two users may have one login


async def _save_oauth_user(db: AsyncSession, profile: _Profile, provider_token: str) -> User:
    """Add the user, or bring theirs up to date.

    A login or an address can change hands, so neither says who a person is.
    """
    user = await _account_of(db, profile)
    await _free_login(db, profile.login, user)
    if user is None:
        user = User(
            id=profile.user_id,
            auth_provider=profile.provider,
            github_id=profile.github_id,
        )
        db.add(user)
    user.github_login = profile.login
    user.name = profile.name
    user.email = profile.email
    user.avatar_url = profile.avatar_url
    user.github_token_enc = encrypt(provider_token)
    await db.commit()
    return user


def _token_response(user: User, with_role: bool = False) -> dict[str, Any]:
    details = {
        "id": user.id,
        "login": user.github_login,
        "name": user.name,
        "email": user.email,
        "avatar_url": user.avatar_url,
    }
    if with_role:
        details["role"] = user.role
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": details,
    }


def _is_superadmin_email(email: str) -> bool:
    """Only the address named in the configuration."""
    configured = settings.superadmin_email
    return bool(configured) and email == configured.lower().strip()


# ---------------------------------------------------------------------------
# GitHub OAuth
# ---------------------------------------------------------------------------


@router.get("/login", summary="Start GitHub OAuth flow")
async def login() -> Any:
    """Redirect the user to GitHub for authorization."""
    _require_provider(settings.github_client_id, "GitHub")
    return redirect_to_provider("github", build_authorize_url, settings.github_redirect_uri)


@router.get("/callback", summary="GitHub OAuth callback")
async def oauth_callback(
    code: str,
    answer: ProviderAnswer = Depends(provider_answer),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Handle the GitHub callback: exchange code, upsert user, issue JWT."""
    _require_provider(settings.github_client_id, "GitHub")
    answer.require_same_browser("github")
    token = await _ask_provider(exchange_code(code), "OAuth code exchange failed")
    found = await _ask_provider(fetch_github_user(token), "Failed to fetch GitHub profile")
    profile = _Profile(
        user_id=f"gh-{found.id}",
        provider="github",
        login=found.login,
        name=found.name,
        email=found.email,
        avatar_url=found.avatar_url,
        github_id=found.id,
    )
    return _token_response(await _save_oauth_user(db, profile, token))


# ---------------------------------------------------------------------------
# Google OAuth
# ---------------------------------------------------------------------------


@router.get("/google/login", summary="Start Google OAuth flow")
async def google_login() -> Any:
    """Redirect the user to Google for authorization."""
    _require_provider(settings.google_client_id, "Google")
    return redirect_to_provider("google", build_google_authorize_url, settings.google_redirect_uri)


@router.get("/google/callback", summary="Google OAuth callback")
async def google_callback(
    code: str,
    answer: ProviderAnswer = Depends(provider_answer),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Handle the Google callback: exchange code, upsert user, issue JWT."""
    _require_provider(settings.google_client_id, "Google")
    answer.require_same_browser("google")
    token = await _ask_provider(exchange_google_code(code), "Google code exchange failed")
    found = await _ask_provider(fetch_google_user(token), "Failed to fetch Google profile")
    if not found.verified_email:
        raise HTTPException(status_code=400, detail="Google email not verified")

    profile = _Profile(
        user_id=f"go-{found.id}",
        provider="google",
        login=f"google:{found.email}",  # the email is the login key for Google users
        name=found.name,
        email=found.email,
        avatar_url=found.picture,
    )
    return _token_response(await _save_oauth_user(db, profile, token))


# ---------------------------------------------------------------------------
# Local (email + password) authentication
# ---------------------------------------------------------------------------


class SignupRequest(BaseModel):
    email: str
    password: str
    name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


def _require_credentials(email: str, password: str) -> None:
    if not email or not password:
        raise HTTPException(status_code=422, detail="Email and password are required")


def _password_matches(password: str, user: User | None) -> bool:
    if user is None or not user.password_hash:
        return False
    return verify_password(password, user.password_hash)


@router.post("/signup", summary="Register with email and password")
async def local_signup(
    body: SignupRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Create a new local user with email and password.

    The password is hashed with bcrypt before storage.
    Returns a JWT access token on success.
    """
    _require_credentials(body.email, body.password)
    if len(body.password) < 6:
        raise HTTPException(status_code=422, detail="Password must be at least 6 characters")

    email = body.email.lower().strip()
    login_key = f"local:{email}"
    if await _user_by_login(db, login_key):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        id=f"lo-{uuid.uuid4().hex[:16]}",
        auth_provider="local",
        github_login=login_key,
        name=body.name or body.email.split("@")[0],
        email=email,
        avatar_url="",
        password_hash=hash_password(body.password),
        role=UserRole.superadmin if _is_superadmin_email(email) else UserRole.user,
    )
    db.add(user)
    await db.commit()
    return _token_response(user, with_role=True)


@router.post("/login", summary="Login with email and password")
async def local_login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Authenticate with email and password. Returns a JWT access token."""
    _require_credentials(body.email, body.password)
    user = await _user_by_login(db, f"local:{body.email.lower().strip()}")
    if not _password_matches(body.password, user):
        # one message for an unknown address and a wrong password: do not reveal who is registered
        raise HTTPException(status_code=401, detail="Invalid email or password")
    assert user is not None

    # Auto-promote to superadmin if email matches config
    if _is_superadmin_email(user.email.lower()) and user.role != UserRole.superadmin:
        user.role = UserRole.superadmin
        await db.commit()

    return _token_response(user, with_role=True)


# ---------------------------------------------------------------------------
# Common
# ---------------------------------------------------------------------------


@router.get("/me", summary="Get current user info")
async def get_me(user: User = Depends(get_current_user)) -> Any:
    """Return the currently authenticated user."""
    return {
        "id": user.id,
        "login": user.github_login,
        "github_login": user.github_login,
        "auth_provider": user.auth_provider,
        "name": user.name,
        "email": user.email,
        "avatar_url": user.avatar_url,
        "role": user.role,
    }


@router.post("/logout", summary="Logout (client-side)")
async def logout() -> Any:
    """JWTs are stateless -- the client should discard the token."""
    return {"detail": "Token discarded. Please delete it on the client."}


# ---------------------------------------------------------------------------
# API Key management
# ---------------------------------------------------------------------------


def _parse_scopes(scopes: str) -> list[str]:
    requested = [s.strip() for s in scopes.split(",") if s.strip()]
    invalid = validate_scopes(requested)
    if invalid:
        raise HTTPException(status_code=400, detail=f"Invalid scopes: {', '.join(invalid)}")
    return requested


def _iso(moment: datetime | None) -> str | None:
    return moment.isoformat() if moment else None


def _key_details(key: ApiKey) -> dict[str, Any]:
    """What may be shown of a stored key."""
    return {
        "id": key.id,
        "name": key.name,
        "prefix": key.prefix,
        "scopes": (key.scopes or "*").split(","),
        "expires_at": _iso(key.expires_at),
        "last_used_at": _iso(key.last_used_at),
        "usage_count": key.usage_count or 0,
        "created_at": _iso(key.created_at) or "",
    }


@router.post(
    "/api-keys",
    status_code=201,
    summary="Create an API key for programmatic access",
    description="Returns the raw key once. Store it securely -- it cannot be retrieved again.",
)
async def create_api_key(
    name: str = Query(description="A label for this key (e.g. 'CI pipeline')"),
    scopes: str = Query(
        default="*",
        description="Comma-separated scopes (e.g. 'read:repos,read:analysis'). '*' = full access.",
    ),
    expires_in_days: int | None = Query(
        default=None,
        ge=1,
        le=365,
        description="Key expires after N days. Null = never expires.",
    ),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Create a new API key with optional scopes and expiration."""
    scope_list = _parse_scopes(scopes)
    key_id = uuid.uuid4().hex[:12]
    raw_key = f"eidos_{secrets.token_urlsafe(32)}"
    prefix = raw_key[:12]
    expires_at = datetime.now(UTC) + timedelta(days=expires_in_days) if expires_in_days else None

    await store_if_anonymous(db, user)
    db.add(
        ApiKey(
            id=key_id,
            user_id=user.id,
            name=name,
            key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            prefix=prefix,
            scopes=",".join(scope_list),
            expires_at=expires_at,
        )
    )
    await db.commit()

    return {
        "id": key_id,
        "name": name,
        "key": raw_key,
        "prefix": prefix,
        "scopes": scope_list,
        "expires_at": _iso(expires_at),
    }


@router.get(
    "/api-keys",
    summary="List your active API keys",
    description="Returns key metadata (not the raw key). Use prefix to identify keys.",
)
async def list_api_keys(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """List all active API keys for the current user."""
    result = await db.execute(
        select(ApiKey)
        .where(ApiKey.user_id == user.id, ApiKey.is_active.is_(True))
        .order_by(ApiKey.created_at.desc())
    )
    return [_key_details(k) for k in result.scalars().all()]


@router.delete(
    "/api-keys/{key_id}",
    summary="Revoke an API key",
    description="Deactivates the key. It can no longer be used for authentication.",
)
async def revoke_api_key(
    key_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Revoke (deactivate) an API key."""
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id))
    key = result.scalar_one_or_none()
    if key is None:
        raise HTTPException(status_code=404, detail="API key not found")

    key.is_active = False
    await db.commit()
    return {"detail": "API key revoked"}


@router.get(
    "/api-keys/scopes",
    summary="List available API key scopes",
    description="Returns all valid scopes that can be assigned to API keys.",
)
async def list_scopes() -> Any:
    """Return the scope catalog."""
    return {"scopes": SCOPES}
