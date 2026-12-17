#!/usr/bin/env python3
"""Check that a started stack works from the outside: ``python stack_smoke.py http://localhost:3000``.

Everything goes through the web app, so one run proves that it is served, that it reaches the API, that the API
reaches a migrated database, that signing in sticks, and that the worker analyses a repository.
"""

from __future__ import annotations

import json
import secrets
import sys
import time
import urllib.error
import urllib.request

# small, public and stable; the worker has to clone it, so the check needs the internet
REPOSITORY = {"name": "markupsafe", "url": "https://github.com/pallets/markupsafe", "default_branch": "main"}


class Broken(Exception):
    """The stack does not do what it should."""


def _ask(address: str, path: str, body: object = None, cookie: str = "") -> tuple[int, str, str]:
    """Status, body and the cookie set; status 0 when nothing answers."""
    headers = {"cookie": cookie}
    if body is not None:
        headers |= {"content-type": "application/json", "origin": address}
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(f"{address}{path}", data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            return answer.status, answer.read().decode(), answer.headers.get("set-cookie", "")
    except urllib.error.HTTPError as refused:
        return refused.code, refused.read().decode(), ""
    except OSError as silent:
        return 0, str(silent), ""


def _expect(address: str, path: str, body: object = None, cookie: str = "") -> str:
    status, text, set_cookie = _ask(address, path, body, cookie)
    if not 200 <= status < 300:
        raise Broken(f"{path} answered {status}: {text[:300]}")
    return set_cookie


def _wait_for(address: str, path: str, wait: float) -> None:
    deadline = time.monotonic() + wait
    while _ask(address, path)[0] != 200:
        if time.monotonic() >= deadline:
            break
        time.sleep(3)
    _expect(address, path)


def _json(address: str, path: str, cookie: str, body: object = None) -> dict:
    status, text, _ = _ask(address, path, body, cookie)
    if not 200 <= status < 300:
        raise Broken(f"{path} answered {status}: {text[:300]}")
    answer: dict = json.loads(text)
    return answer


def _analyse(address: str, cookie: str, wait: float) -> None:
    """Queues one analysis and waits for the worker to finish it."""
    repo = _json(address, "/api/repos", cookie, REPOSITORY)["id"]
    _json(address, f"/api/repos/{repo}/ingest", cookie, {})
    deadline = time.monotonic() + wait
    while True:
        snapshot = _json(address, f"/api/repos/{repo}/status", cookie)["snapshots"][0]
        if snapshot["status"] == "completed":
            return
        if snapshot["status"] == "failed" or time.monotonic() >= deadline:
            raise Broken(f"the analysis is {snapshot['status']}: {snapshot.get('error_message')}")
        time.sleep(3)


def check(address: str, wait: float = 180, analysis_wait: float = 300) -> None:
    _wait_for(address, "/api/health/ready", wait)
    _expect(address, "/login")
    # a new account each time: the check may run against a database that is kept
    account = {"email": f"smoke-{secrets.token_hex(4)}@example.com", "password": secrets.token_urlsafe(16)}
    cookie = _expect(address, "/api/auth/signup", account).split(";")[0]
    if not cookie:
        raise Broken("signing up set no session cookie")
    _expect(address, "/api/auth/me", cookie=cookie)
    _expect(address, "/api/repos", cookie=cookie)
    _analyse(address, cookie, analysis_wait)


def main() -> int:
    address = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000"
    try:
        check(address.rstrip("/"))
    except Broken as problem:
        print(f"stack check failed: {problem}")
        return 1
    print(f"the stack at {address} works")
    return 0


if __name__ == "__main__":
    sys.exit(main())
