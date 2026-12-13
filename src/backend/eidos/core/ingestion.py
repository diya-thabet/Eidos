from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

import git

from eidos.core.config import settings

logger = logging.getLogger(__name__)


def _inject_token(url: str, token: str) -> str:
    """
    Inject an access token into a Git HTTPS URL.

    Supports:
      - GitHub:       https://TOKEN@github.com/org/repo.git
      - GitLab:       https://oauth2:TOKEN@gitlab.com/org/repo.git
      - Azure DevOps: https://TOKEN@dev.azure.com/org/project/_git/repo
      - Bitbucket:    https://x-token-auth:TOKEN@bitbucket.org/org/repo.git
      - Generic:      https://TOKEN@host/path
    """
    if not token or not url.startswith("http"):
        return url

    parsed = urlparse(url)
    host = parsed.hostname or ""

    if "gitlab" in host:
        userinfo = f"oauth2:{token}"
    elif "bitbucket" in host:
        userinfo = f"x-token-auth:{token}"
    else:
        # GitHub, Azure DevOps, generic
        userinfo = token

    authed = parsed._replace(
        netloc=f"{userinfo}@{parsed.hostname}" + (f":{parsed.port}" if parsed.port else "")
    )
    return urlunparse(authed)


def _force_remove_tree(dest: Path) -> None:
    """Remove a directory tree, handling Windows read-only .git files."""
    import stat

    def _on_rm_error(_func: Any, path: str, _exc_info: Any) -> None:
        # Clear read-only flag and retry
        try:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            _func(path)
        except OSError:
            pass

    if not dest.exists():
        return
    # Try normal removal first, fall back to force removal on Windows
    try:
        shutil.rmtree(dest)
    except (PermissionError, OSError):
        shutil.rmtree(dest, onerror=_on_rm_error)


def clone_repo(
    url: str,
    branch: str,
    dest: Path,
    commit_sha: str | None = None,
    token: str = "",
) -> str:
    """Clone a repo and checkout the requested commit. Returns the resolved SHA."""
    _force_remove_tree(dest)
    # Only create the PARENT directory; let git clone create 'dest' itself.
    # git clone fails if the target directory already exists (even empty).
    dest.parent.mkdir(parents=True, exist_ok=True)

    clone_url = _inject_token(url, token)

    logger.info("Cloning %s (branch=%s) -> %s", url, branch, dest)
    try:
        repo = git.Repo.clone_from(
            clone_url,
            str(dest),
            branch=branch,
        )
    except git.exc.GitCommandError as e:
        # If the branch was not found, retry without specifying a branch
        # (uses the remote's default branch)
        if "not found in upstream" in str(e) or "Could not find remote branch" in str(e):
            logger.warning("Branch '%s' not found, falling back to default branch", branch)
            _force_remove_tree(dest)
            repo = git.Repo.clone_from(
                clone_url,
                str(dest),
            )
        else:
            raise

    if commit_sha:
        repo.git.checkout(commit_sha)
        return commit_sha

    return repo.head.commit.hexsha


def count_repo_commits(repo_path: Path) -> int:
    """Return the number of commits reachable from HEAD."""
    try:
        repo = git.Repo(repo_path)
        return sum(1 for _ in repo.iter_commits("HEAD"))
    except Exception:
        logger.debug("Could not count commits for %s", repo_path, exc_info=True)
        return 0


def repo_clone_path(repo_id: str, commit_sha: str) -> Path:
    return Path(settings.repos_data_dir) / repo_id / commit_sha
