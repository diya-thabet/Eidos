"""
Access control with authentication enabled.

Every test acts as a signed-in caller who must NOT be able to do something.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.core.config import settings
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import (
    ApiKey,
    QualityGate,
    Repo,
    RepoPermission,
    RepoSnapshot,
    SnapshotStatus,
    SnapshotTag,
    Team,
    TeamMember,
    TeamRole,
    User,
    UserRole,
)
from tests.conftest import create_tables, drop_tables, override_get_db

ALICE = "eidos_test_key_alice"  # owns alice-repo
BOB = "eidos_test_key_bob"  # ordinary user with no access
VERA = "eidos_test_key_vera"  # viewer on alice-repo
ROOT = "eidos_test_key_root"  # superadmin
SAM = "eidos_test_key_sam"  # support: reads everything, changes nothing

# One harmless request body per route is not needed: access is refused before validation.
_PATH_VALUES = {
    "repo_id": "alice-repo",
    "snapshot_id": "s1",
    "other_snapshot_id": "s1",
    "fq_name": "A.B",
    "gate_id": "1",
    "tag": "v1",
    "days": "1",
    "user_id": "vera",
}


def _repo_routes() -> list[tuple[str, str]]:
    routes = []
    for path, operations in app.openapi()["paths"].items():
        if "{repo_id}" not in path:
            continue
        for method in operations:
            concrete = re.sub(r"\{(\w+)\}", lambda m: _PATH_VALUES.get(m[1], "x"), path)
            routes.append((method.upper(), concrete))
    return sorted(routes)


def _user(uid: str, role: UserRole = UserRole.user) -> User:
    return User(
        id=uid,
        github_login=uid,
        name=uid,
        email=f"{uid}@example.com",
        avatar_url="",
        github_token_enc="",
        role=role,
    )


def _key(uid: str, raw: str) -> ApiKey:
    return ApiKey(
        id=f"k-{uid}",
        user_id=uid,
        name=uid,
        prefix=raw[:11],
        scopes="*",
        is_active=True,
        key_hash=hashlib.sha256(raw.encode()).hexdigest(),
    )


@pytest_asyncio.fixture(autouse=True)
async def world(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    from eidos.auth.permission_cache import permission_cache

    monkeypatch.setattr(settings, "auth_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    permission_cache.clear()
    await drop_tables()
    await create_tables()
    async for db in override_get_db():
        for uid, raw in (("alice", ALICE), ("bob", BOB), ("vera", VERA)):
            db.add(_user(uid))
            db.add(_key(uid, raw))
        db.add(_user("root", UserRole.superadmin))
        db.add(_key("root", ROOT))
        db.add(_user("sam", UserRole.support))
        db.add(_key("sam", SAM))
        db.add(Repo(id="alice-repo", name="secret", url="https://example.com/a", owner_id="alice"))
        db.add(RepoSnapshot(id="s1", repo_id="alice-repo", status=SnapshotStatus.completed))
        db.add(SnapshotTag(snapshot_id="s1", tag="alice-only", created_by="alice"))
        db.add(Repo(id="bob-repo", name="mine", url="https://example.com/b", owner_id="bob"))
        db.add(RepoSnapshot(id="s-bob", repo_id="bob-repo", status=SnapshotStatus.completed))
        db.add(QualityGate(id=1, repo_id="alice-repo", name="alice gate"))
        db.add(RepoPermission(repo_id="alice-repo", user_id="vera", level="viewer"))
        db.add(Team(id="bobteam", name="bobteam", created_by="bob"))
        db.add(TeamMember(team_id="bobteam", user_id="bob", role=TeamRole.admin))
        await db.commit()
    yield
    await drop_tables()
    permission_cache.clear()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


def _as(raw: str) -> dict[str, str]:
    return {"X-API-Key": raw}


async def test_there_are_repo_routes_to_guard() -> None:
    assert len(_repo_routes()) > 30


@pytest.mark.parametrize(("method", "path"), _repo_routes())
async def test_stranger_cannot_reach_any_repo_route(
    client: AsyncClient, method: str, path: str
) -> None:
    response = await client.request(method, path, headers=_as(BOB), json={})
    assert response.status_code == 404
    assert response.json()["detail"] == "Repo not found"


def _foreign_routes() -> list[tuple[str, str]]:
    """Bob's own repository in the path, combined with a snapshot or gate of Alice's."""
    return [
        (method, path.replace("/repos/alice-repo", "/repos/bob-repo"))
        for method, path in _repo_routes()
        if "/s1" in path or "gate" in path and path.endswith("/1")
    ]


@pytest.mark.parametrize(("method", "path"), _foreign_routes())
async def test_own_repo_does_not_open_another_repos_data(
    client: AsyncClient, method: str, path: str
) -> None:
    # Gate routes are tried with Bob's snapshot too, so that only the gate is foreign.
    if "gate" in path and path.endswith("/1"):
        path = path.replace("/snapshots/s1", "/snapshots/s-bob")
    response = await client.request(method, path, headers=_as(BOB), json={})
    assert response.status_code == 404
    assert response.json()["detail"] in ("Snapshot not found", "Quality gate not found")


def test_every_repository_route_names_its_repository_repo_id() -> None:
    nested = [path for path in app.openapi()["paths"] if path.startswith("/repos/{")]
    assert nested
    assert [path for path in nested if not path.startswith("/repos/{repo_id}")] == []


async def test_owner_and_superadmin_still_reach_the_repo(client: AsyncClient) -> None:
    for raw in (ALICE, ROOT):
        response = await client.get("/repos/alice-repo/status", headers=_as(raw))
        assert response.status_code == 200


async def test_repo_list_only_shows_accessible_repos(client: AsyncClient) -> None:
    listed = (await client.get("/repos", headers=_as(BOB))).json()
    assert [repo["id"] for repo in listed] == ["bob-repo"]
    expected = {ALICE: {"alice-repo"}, VERA: {"alice-repo"}, ROOT: {"alice-repo", "bob-repo"}}
    for raw, repo_ids in expected.items():
        listed = (await client.get("/repos", headers=_as(raw))).json()
        assert {repo["id"] for repo in listed} == repo_ids


async def test_tag_statistics_do_not_count_other_users_repos(client: AsyncClient) -> None:
    assert (await client.get("/repos/tags/stats", headers=_as(BOB))).json() == []


async def test_viewer_can_read_but_not_change(client: AsyncClient) -> None:
    assert (await client.get("/repos/alice-repo/status", headers=_as(VERA))).status_code == 200
    for method, path in (
        ("PATCH", "/repos/alice-repo"),
        ("DELETE", "/repos/alice-repo"),
        ("POST", "/repos/alice-repo/ingest"),
    ):
        response = await client.request(method, path, headers=_as(VERA), json={})
        assert response.status_code == 403, (method, path)


async def test_support_reads_any_repo_but_changes_none(client: AsyncClient) -> None:
    assert (await client.get("/repos/alice-repo/status", headers=_as(SAM))).status_code == 200
    assert len((await client.get("/repos", headers=_as(SAM))).json()) == 2
    response = await client.post("/repos/alice-repo/ingest", headers=_as(SAM))
    assert response.status_code == 403


async def test_team_admin_cannot_grant_a_repo_they_cannot_manage(client: AsyncClient) -> None:
    body = {"repo_id": "alice-repo", "level": "owner"}
    response = await client.post("/teams/bobteam/repos", headers=_as(BOB), json=body)
    assert response.status_code == 404


async def test_full_scope_key_cannot_exceed_its_owners_role(client: AsyncClient) -> None:
    response = await client.get("/admin/users", headers=_as(BOB))
    assert response.status_code == 403


async def test_ordinary_user_cannot_manage_llm_providers(client: AsyncClient) -> None:
    response = await client.post("/admin/llm-providers", headers=_as(BOB), json={})
    assert response.status_code == 403


@pytest.mark.parametrize("method", ["GET", "PATCH"])
async def test_settings_need_a_superadmin(client: AsyncClient, method: str) -> None:
    anonymous = await client.request(method, "/settings", json={})
    ordinary = await client.request(method, "/settings", headers=_as(BOB), json={})
    root = await client.request(method, "/settings", headers=_as(ROOT), json={})
    assert (anonymous.status_code, ordinary.status_code, root.status_code) == (401, 403, 200)


async def test_branch_listing_needs_sign_in(client: AsyncClient) -> None:
    response = await client.post("/repos/branches", json={"url": "https://example.com/a.git"})
    assert response.status_code == 401


@pytest.mark.parametrize("url", ["--upload-pack=touch x", "ext::sh -c id", "file:///etc"])
async def test_branch_listing_refuses_non_web_urls(client: AsyncClient, url: str) -> None:
    response = await client.post("/repos/branches", headers=_as(ALICE), json={"url": url})
    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/webhooks/github", "/webhooks/gitlab", "/webhooks/push"])
async def test_unsigned_webhooks_are_refused_without_a_secret(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    monkeypatch.setattr(settings, "webhook_secret", "")
    response = await client.post(path, json={})
    assert response.status_code == 503


def test_startup_refuses_the_public_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from eidos.core.config import Settings

    monkeypatch.setattr(settings, "secret_key", Settings.model_fields["secret_key"].default)
    with pytest.raises(RuntimeError, match="EIDOS_SECRET_KEY"):
        settings.check_secure()


@pytest.mark.parametrize(
    ("method", "path"),
    [("POST", "chat"), ("GET", "status"), ("GET", "models")],
)
async def test_ordinary_user_cannot_use_the_configured_models(
    client: AsyncClient, method: str, path: str
) -> None:
    """They spend the administrator's key and name internal addresses."""
    url = f"/admin/llm-providers/{path}"
    ordinary = await client.request(method, url, headers=_as(BOB), json={"message": "hi"})
    root = await client.request(method, url, headers=_as(ROOT), json={"message": "hi"})
    assert ordinary.status_code == 403
    assert root.status_code != 403
