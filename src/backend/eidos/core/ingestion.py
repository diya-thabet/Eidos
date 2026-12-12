from __future__ import annotations

import hashlib
import logging
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

import git

from eidos.core.config import settings

logger = logging.getLogger(__name__)

# Extensions we index
LANGUAGE_MAP: dict[str, str] = {
    # C#
    ".cs": "csharp",
    ".csx": "csharp",
    ".csproj": "xml",
    ".sln": "solution",
    # Java
    ".java": "java",
    # Python
    ".py": "python",
    ".pyi": "python",
    # TypeScript
    ".ts": "typescript",
    ".tsx": "tsx",
    # Go
    ".go": "go",
    # Rust
    ".rs": "rust",
    # C
    ".c": "c",
    ".h": "c",
    # C++
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hxx": "cpp",
    # Config / data
    ".json": "json",
    ".xml": "xml",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".md": "markdown",
    ".sql": "sql",
    ".config": "xml",
    ".props": "xml",
    ".targets": "xml",
}

# Skip these directories
SKIP_DIRS = {".git", "bin", "obj", "node_modules", ".vs", "packages", "TestResults", "artifacts"}

# Max single file size to index (1 MB)
MAX_FILE_SIZE = 1_048_576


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


def detect_language(path: str) -> str | None:
    ext = os.path.splitext(path)[1].lower()
    return LANGUAGE_MAP.get(ext)


def hash_file(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_files(repo_dir: Path) -> list[dict[str, Any]]:
    """Walk the repo and return file metadata for indexable files."""
    results: list[dict[str, Any]] = []
    resolved_root = repo_dir.resolve()
    for root, dirs, files in os.walk(repo_dir):
        # Prune skipped directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            filepath = Path(root) / name
            # Path traversal protection: ensure file is inside repo_dir
            try:
                filepath.resolve().relative_to(resolved_root)
            except ValueError:
                logger.warning("Skipping path-traversal attempt: %s", filepath)
                continue
            rel_path = filepath.relative_to(repo_dir).as_posix()
            if ".." in rel_path:
                logger.warning("Skipping suspicious relative path: %s", rel_path)
                continue
            lang = detect_language(name)
            if lang is None:
                continue
            try:
                size = filepath.stat().st_size
            except OSError:
                continue
            if size > MAX_FILE_SIZE or size == 0:
                continue
            results.append(
                {
                    "path": rel_path,
                    "language": lang,
                    "hash": hash_file(filepath),
                    "size_bytes": size,
                }
            )
    logger.info("Scanned %d indexable files in %s", len(results), repo_dir)
    return results


def repo_clone_path(repo_id: str, commit_sha: str) -> Path:
    return Path(settings.repos_data_dir) / repo_id / commit_sha
