"""The smoke check passes on a working stack and fails on a broken one."""

from __future__ import annotations

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import stack_smoke


class _Stack(BaseHTTPRequestHandler):
    """A web app in front of an API, as far as the check looks."""

    keeps_the_cookie = True

    def _answer(self, status: int, body: object, cookie: str = "") -> None:
        self.send_response(status)
        if cookie:
            self.send_header("set-cookie", cookie)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self) -> None:
        signed_in = "eidos_session=t" in self.headers.get("cookie", "")
        if self.path in ("/api/health/ready", "/login"):
            self._answer(200, {})
        elif signed_in:
            self._answer(200, [] if self.path == "/api/repos" else {"id": "u1"})
        else:
            self._answer(401, {"detail": "Not authenticated"})

    def do_POST(self) -> None:
        cookie = "eidos_session=t; HttpOnly" if self.keeps_the_cookie else ""
        self._answer(200, {"user": {}}, cookie)

    def log_message(self, *args: object) -> None:
        pass


class StackSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        _Stack.keeps_the_cookie = True
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Stack)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.address = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_a_working_stack_passes(self) -> None:
        stack_smoke.check(self.address, wait=5)

    def test_a_sign_in_that_does_not_stick_fails(self) -> None:
        _Stack.keeps_the_cookie = False

        with self.assertRaises(stack_smoke.Broken):
            stack_smoke.check(self.address, wait=5)

    def test_a_stack_that_never_comes_up_fails(self) -> None:
        with self.assertRaises(stack_smoke.Broken):
            stack_smoke.check("http://127.0.0.1:1", wait=0)


if __name__ == "__main__":
    unittest.main()
