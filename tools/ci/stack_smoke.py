#!/usr/bin/env python3
"""Check that a started stack works from the outside: ``python stack_smoke.py http://localhost:3000``.

Everything goes through the web app, so one run proves that it is served, that it reaches the API, that the API
reaches a migrated database, and that signing in sticks.
"""

from __future__ import annotations

import json
import secrets
import sys
import time
import urllib.error
import urllib.request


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
    if status != 200:
        raise Broken(f"{path} answered {status}: {text[:300]}")
    return set_cookie


def _wait_for(address: str, path: str, wait: float) -> None:
    deadline = time.monotonic() + wait
    while _ask(address, path)[0] != 200:
        if time.monotonic() >= deadline:
            break
        time.sleep(3)
    _expect(address, path)


def check(address: str, wait: float = 180) -> None:
    _wait_for(address, "/api/health/ready", wait)
    _expect(address, "/login")
    # a new account each time: the check may run against a database that is kept
    account = {"email": f"smoke-{secrets.token_hex(4)}@example.com", "password": secrets.token_urlsafe(16)}
    cookie = _expect(address, "/api/auth/signup", account).split(";")[0]
    if not cookie:
        raise Broken("signing up set no session cookie")
    _expect(address, "/api/auth/me", cookie=cookie)
    _expect(address, "/api/repos", cookie=cookie)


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
