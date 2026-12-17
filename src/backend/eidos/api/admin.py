"""
Admin API endpoints.

All endpoints require ``superadmin`` or ``admin`` role (except where noted).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.auth.dependencies import require_role
from eidos.auth.scopes import require_scope
from eidos.core.config import settings
from eidos.storage.database import get_db
from eidos.storage.models import User, UserRole

router = APIRouter(dependencies=[Depends(require_scope("admin:users"))])


# -------------------------------------------------------------------
# Schemas
# -------------------------------------------------------------------


class UserOut(BaseModel):
    id: str
    github_login: str
    name: str
    email: str
    role: str
    auth_provider: str = "local"
    created_at: str

    model_config = {"from_attributes": True}


class RoleUpdate(BaseModel):
    role: str


class SystemInfo(BaseModel):
    edition: str
    version: str
    auth_enabled: bool
    rate_limit_enabled: bool = False
    superadmin_email: str = ""
    python_version: str = ""
    parsers: int
    users: int
    repos: int


# -------------------------------------------------------------------
# System info (superadmin only)
# -------------------------------------------------------------------


@router.get(
    "/system",
    response_model=SystemInfo,
    dependencies=[Depends(require_role("superadmin"))],
)
async def system_info(db: AsyncSession = Depends(get_db)) -> Any:
    import sys

    from eidos.engine.languages.parser_registry import supported_languages
    from eidos.storage.models import Repo

    user_count = (await db.execute(select(func.count()).select_from(User))).scalar() or 0
    repo_count = (await db.execute(select(func.count()).select_from(Repo))).scalar() or 0
    return SystemInfo(
        edition=settings.edition,
        version=settings.version,
        auth_enabled=settings.auth_enabled,
        rate_limit_enabled=getattr(settings, "rate_limit_enabled", False),
        superadmin_email=getattr(settings, "superadmin_email", "") or "",
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        parsers=len(supported_languages()),
        users=user_count,
        repos=repo_count,
    )


# -------------------------------------------------------------------
# User management
# -------------------------------------------------------------------


@router.get(
    "/users",
    response_model=list[UserOut],
    dependencies=[Depends(require_role("superadmin", "admin", "support"))],
)
async def list_users(db: AsyncSession = Depends(get_db)) -> Any:
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        UserOut(
            id=u.id,
            github_login=u.github_login,
            name=u.name,
            email=u.email,
            role=u.role,
            auth_provider=getattr(u, "auth_provider", "local") or "local",
            created_at=u.created_at.isoformat(),
        )
        for u in users
    ]


@router.put(
    "/users/{user_id}/role",
    response_model=UserOut,
    dependencies=[Depends(require_role("superadmin"))],
)
async def update_user_role(
    user_id: str,
    body: RoleUpdate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    valid_roles = {r.value for r in UserRole}
    if body.role not in valid_roles:
        raise HTTPException(status_code=422, detail=f"Invalid role. Must be one of: {valid_roles}")
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = body.role
    await db.commit()
    await db.refresh(user)
    return UserOut(
        id=user.id,
        github_login=user.github_login,
        name=user.name,
        email=user.email,
        role=user.role,
        auth_provider=getattr(user, "auth_provider", "local") or "local",
        created_at=user.created_at.isoformat(),
    )


# -------------------------------------------------------------------
# Delete user (superadmin only)
# -------------------------------------------------------------------


@router.delete(
    "/users/{user_id}",
    dependencies=[Depends(require_role("superadmin"))],
)
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> Any:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
    return {"status": "ok", "deleted": user_id}
