"""
FastAPI dependency injectors for authentication and authorization.

- ``get_current_user``     -- validate JWT, return User row
- ``get_optional_user``    -- same but returns None if no token
- ``require_repo_access``  -- verify current user owns the repo
- ``require_role``         -- verify current user has the required role
- ``require_quota``        -- verify current user has remaining quota
"""

from __future__ import annotations

import logging
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.auth.metering import check_quota
from eidos.auth.token_service import decode_access_token
from eidos.core.config import settings
from eidos.storage.database import get_db
from eidos.storage.models import Repo, User, UserRole

logger = logging.getLogger(__name__)

# Role hierarchy: higher index = more privilege
_ROLE_HIERARCHY: dict[str, int] = {
    UserRole.user: 0,
    UserRole.support: 1,
    UserRole.employee: 2,
    UserRole.admin: 3,
    UserRole.superadmin: 4,
}


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Authenticate via Bearer JWT or X-API-Key header.

    When ``EIDOS_AUTH_ENABLED`` is false the entire check is skipped
    and a sentinel "anonymous" user is returned.
    """
    if not settings.auth_enabled:
        return _anonymous_user()

    # Try API key first (for CI/CD)
    api_key = request.headers.get("X-API-Key")
    if api_key:
        user = await _authenticate_api_key(api_key, request, db)
        return user

    # Fall back to JWT
    token = _extract_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    found_user = await db.get(User, user_id)
    if found_user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return found_user


async def get_optional_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Like ``get_current_user`` but returns None instead of 401."""
    if not settings.auth_enabled:
        return _anonymous_user()
    try:
        return await get_current_user(request, db)
    except HTTPException:
        return None


async def require_repo_access(
    repo_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Verify the current user owns (or has access to) the repo.

    Checks: cache > admin role > owner > RepoPermission > TeamRepoAccess.
    Raises 404 (not 403) to avoid leaking existence of other repos.
    """
    if not settings.auth_enabled:
        return user

    # Admins+ can access any repo
    if _role_level(user.role) >= _ROLE_HIERARCHY[UserRole.admin]:
        return user

    # Check cache first
    from eidos.auth.permission_cache import _repo_access_key, permission_cache

    cache_key = _repo_access_key(user.id, repo_id)
    if permission_cache.get(cache_key) is True:
        return user

    # Check ownership
    result = await db.execute(
        select(Repo).where(
            Repo.id == repo_id,
            Repo.owner_id == user.id,
        )
    )
    if result.scalar_one_or_none() is not None:
        permission_cache.set(cache_key, True)
        return user

    # Check resource-level permissions
    from eidos.storage.models import RepoPermission, TeamMember, TeamRepoAccess

    perm_result = await db.execute(
        select(RepoPermission).where(
            RepoPermission.repo_id == repo_id,
            RepoPermission.user_id == user.id,
        )
    )
    if perm_result.scalar_one_or_none() is not None:
        permission_cache.set(cache_key, True)
        return user

    # Check team-level access
    team_result = await db.execute(
        select(TeamRepoAccess)
        .join(TeamMember, TeamMember.team_id == TeamRepoAccess.team_id)
        .where(
            TeamRepoAccess.repo_id == repo_id,
            TeamMember.user_id == user.id,
        )
    )
    if team_result.scalar_one_or_none() is not None:
        permission_cache.set(cache_key, True)
        return user

    raise HTTPException(status_code=404, detail="Repo not found")


def require_role(*allowed_roles: str) -> Any:
    """
    FastAPI dependency factory: require the user to have one of the given roles.

    Usage:
        @router.get("/admin/users", dependencies=[Depends(require_role("superadmin", "admin"))])

    Enforced whenever authentication is enabled, in every edition.
    """

    async def _check(user: User = Depends(get_current_user)) -> User:
        if not settings.auth_enabled:
            return user
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return _check


def require_quota(action: str) -> Any:
    """
    FastAPI dependency factory: check the user's usage quota before proceeding.

    In ``internal`` edition all quota checks are bypassed.
    """

    async def _check(
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        if settings.edition == "internal":
            return user
        if not settings.auth_enabled:
            return user
        # Internal roles (employee+) have unlimited access
        if _role_level(user.role) >= _ROLE_HIERARCHY[UserRole.employee]:
            return user
        allowed, reason = await check_quota(user.id, action, db)
        if not allowed:
            raise HTTPException(status_code=429, detail=reason)
        return user

    return _check


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------


def _role_level(role: str) -> int:
    return _ROLE_HIERARCHY.get(role, 0)


def _extract_token(request: Request) -> str | None:
    """Extract Bearer token from the Authorization header."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return None


ANONYMOUS_ID = "anonymous"


async def store_if_anonymous(db: AsyncSession, user: User) -> None:
    """Give the built-in user a row before something is saved in its name.

    With sign-in off, requests act as a user that exists only in memory, and the database refuses a
    record that points at no user. The stored row has no special rights.
    """
    if user.id != ANONYMOUS_ID or await db.get(User, ANONYMOUS_ID) is not None:
        return
    row = _anonymous_user()
    row.role = UserRole.user
    db.add(row)
    await db.flush()


def _anonymous_user() -> User:
    """Synthetic user for when auth is disabled."""
    u = User(
        id=ANONYMOUS_ID,
        github_login="anonymous",
        name="Anonymous",
        email="",
        avatar_url="",
        github_token_enc="",
        role=UserRole.superadmin,  # anonymous in dev mode = full access
    )
    return u


async def _authenticate_api_key(raw_key: str, request: Request, db: AsyncSession) -> User:
    """Validate an API key, store scopes on request, track usage."""
    import hashlib
    from datetime import UTC, datetime

    from eidos.storage.models import ApiKey

    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    result = await db.execute(
        select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
    )
    api_key = result.scalar_one_or_none()
    if api_key is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Check expiration
    if api_key.expires_at is not None:
        now = datetime.now(UTC)
        if api_key.expires_at.tzinfo is None:
            # Naive datetime comparison
            exp = api_key.expires_at.replace(tzinfo=UTC)
        else:
            exp = api_key.expires_at
        if now > exp:
            raise HTTPException(status_code=401, detail="API key expired")

    # A key made while sign-in was off belongs to nobody, and must not work once it is on.
    if api_key.user_id == ANONYMOUS_ID:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Store scopes on request state for scope checking
    request.state.api_key_scopes = api_key.scopes or "*"

    # Track usage
    api_key.last_used_at = datetime.now(UTC)
    api_key.usage_count = (api_key.usage_count or 0) + 1

    user = await db.get(User, api_key.user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="API key owner not found")

    return user
