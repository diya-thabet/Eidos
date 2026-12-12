"""
Who may do what to which repository.

``guard_repo_path`` is installed on the whole application, so every route with a
``{repo_id}`` path parameter is protected, including routes added later.
"""

from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException, Request
from sqlalchemy import ColumnElement, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.auth.dependencies import get_current_user
from eidos.core.config import settings
from eidos.storage.database import get_db
from eidos.storage.models import (
    Repo,
    RepoPermission,
    RepoPermissionLevel,
    RepoSnapshot,
    TeamMember,
    TeamRepoAccess,
    User,
    UserRole,
)

_RANK = {
    RepoPermissionLevel.viewer: 1,
    RepoPermissionLevel.editor: 2,
    RepoPermissionLevel.owner: 3,
}
_GLOBAL_ADMINS = (UserRole.superadmin, UserRole.admin)
# Support staff may look at any repository but change none.
_GLOBAL_READERS = (*_GLOBAL_ADMINS, UserRole.support)
_REPO_ITSELF = "/repos/{repo_id}"
_SNAPSHOT_PARAMS = ("snapshot_id", "other_snapshot_id")
# POST routes that only read the repository.
_READ_ONLY_POSTS = ("/ask", "/classify")


def required_level(method: str, route_path: str) -> RepoPermissionLevel:
    """The lowest repository permission that allows this request."""
    if method in ("GET", "HEAD", "OPTIONS"):
        return RepoPermissionLevel.viewer
    if route_path == _REPO_ITSELF:
        return RepoPermissionLevel.owner
    if route_path.endswith(_READ_ONLY_POSTS):
        return RepoPermissionLevel.viewer
    return RepoPermissionLevel.editor


def visible_repos(user: User) -> ColumnElement[bool]:
    """SQL condition selecting the repositories the user has any access to."""
    if not settings.auth_enabled or user.role in _GLOBAL_READERS:
        return true()
    direct = select(RepoPermission.repo_id).where(RepoPermission.user_id == user.id)
    through_team = (
        select(TeamRepoAccess.repo_id)
        .join(TeamMember, TeamMember.team_id == TeamRepoAccess.team_id)
        .where(TeamMember.user_id == user.id)
    )
    return or_(Repo.owner_id == user.id, Repo.id.in_(direct), Repo.id.in_(through_team))


async def _granted_rank(db: AsyncSession, user: User, repo_id: str) -> int:
    """The highest rank the user holds on the repository; 0 means none."""
    floor = _RANK[RepoPermissionLevel.viewer] if user.role in _GLOBAL_READERS else 0
    owned = select(Repo.id).where(Repo.id == repo_id, Repo.owner_id == user.id)
    if (await db.execute(owned)).first() is not None:
        return _RANK[RepoPermissionLevel.owner]
    direct = select(RepoPermission.level).where(
        RepoPermission.repo_id == repo_id, RepoPermission.user_id == user.id
    )
    through_team = (
        select(TeamRepoAccess.level)
        .join(TeamMember, TeamMember.team_id == TeamRepoAccess.team_id)
        .where(TeamRepoAccess.repo_id == repo_id, TeamMember.user_id == user.id)
    )
    levels = [*(await db.scalars(direct)).all(), *(await db.scalars(through_team)).all()]
    return max([floor, *(_RANK.get(RepoPermissionLevel(level), 0) for level in levels)])


async def ensure_repo_level(
    db: AsyncSession, user: User, repo_id: str, needed: RepoPermissionLevel
) -> None:
    """Raise unless the user holds ``needed`` on the repository.

    No access at all answers 404, so that a stranger cannot learn that it exists.
    """
    if not settings.auth_enabled or user.role in _GLOBAL_ADMINS:
        return
    rank = await _granted_rank(db, user, repo_id)
    if rank == 0:
        raise HTTPException(status_code=404, detail="Repo not found")
    if rank < _RANK[needed]:
        raise HTTPException(status_code=403, detail=f"Requires {needed} access to this repo")


async def _ensure_snapshots_belong(
    db: AsyncSession, repo_id: str, path_params: dict[str, Any]
) -> None:
    """Access to a repository must not open a snapshot of another one."""
    for name in _SNAPSHOT_PARAMS:
        if name not in path_params:
            continue
        snapshot = await db.get(RepoSnapshot, path_params[name])
        if snapshot is None or snapshot.repo_id != repo_id:
            raise HTTPException(status_code=404, detail="Snapshot not found")


async def guard_repo_path(request: Request, db: AsyncSession = Depends(get_db)) -> None:
    """Application-wide dependency: authorise any request that names a repository."""
    repo_id = request.path_params.get("repo_id")
    if repo_id is None or not settings.auth_enabled:
        return
    user: Any = await get_current_user(request, db)
    route_path = request.scope["route"].path
    await ensure_repo_level(db, user, repo_id, required_level(request.method, route_path))
    await _ensure_snapshots_belong(db, repo_id, request.path_params)
