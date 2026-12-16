// A stand-in for the Eidos API, so the browser tests need no database. Its data is hostile on purpose.
import { createServer } from "node:http";

const TOKEN = "e2e-secret-token";
const HOSTILE = "<img src=x onerror=alert(1)><script>alert(2)</script>";
const repo = {
  id: "r1",
  name: HOSTILE,
  url: "javascript:alert(3)",
  default_branch: "main",
  created_at: "2026-01-01T00:00:00Z",
  last_indexed_at: null,
};

createServer((request, response) => {
  const answer = (status, body) => {
    response.writeHead(status, { "content-type": "application/json" });
    response.end(JSON.stringify(body));
  };
  if (request.url === "/auth/login") return answer(200, { access_token: TOKEN, user: { name: "E2E" } });
  if (request.headers.authorization !== `Bearer ${TOKEN}`) return answer(401, { detail: "Not authenticated" });
  if (request.url === "/repos") return answer(200, [repo]);
  if (request.url === "/repos/r1/status") return answer(200, { repo_id: "r1", name: HOSTILE, snapshots: [] });
  return answer(404, { detail: "Not found" });
}).listen(8799, "127.0.0.1");
