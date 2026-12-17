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

const snapshot = { id: "s1", status: "completed", file_count: 3, created_at: "2026-01-02T00:00:00Z" };
const AT = "/repos/r1/snapshots/s1";
const older = { ...snapshot, id: "s0", created_at: "2026-01-01T00:00:00Z" };
const changed = { fq_name: HOSTILE, kind: HOSTILE, file_path: HOSTILE, change: "" };
const symbol = {
  id: 1,
  kind: HOSTILE,
  name: HOSTILE,
  fq_name: "a.b/c",
  file_path: HOSTILE,
  start_line: 1,
  end_line: 2,
  source_code: HOSTILE,
};
const dead = { fq_name: HOSTILE, file_path: HOSTILE, start_line: 1 };
const provider = { id: "p1", name: HOSTILE, base_url: HOSTILE, default_model: HOSTILE, has_api_key: true };
const rows = (path, items) => [`${AT}/${path}&limit=1000&offset=0`, { items, total: items.length }];
const inherits = { source_fq_name: HOSTILE, target_fq_name: "a.b/c", edge_type: "inherits" };
// what the graph's first view asks for
const graph = Object.fromEntries([
  rows("symbols?kind=class", [symbol, { ...symbol, id: 2, fq_name: HOSTILE, start_line: 1, end_line: 40 }]),
  ...["interface", "struct", "enum"].map((kind) => rows(`symbols?kind=${kind}`, [])),
  rows("symbols?kind=method", [symbol]),
  ...["function", "constructor"].map((kind) => rows(`symbols?kind=${kind}`, [])),
  rows("edges?edge_type=calls", []),
  rows("edges?edge_type=inherits", [inherits]),
  ...["implements", "uses"].map((type) => rows(`edges?edge_type=${type}`, [])),
]);
const report = {
  ...graph,
  "/admin/llm-providers": [provider],
  "/admin/llm-providers/chat": { error: HOSTILE },
  "/admin/llm-providers/p1/test": { status: "error", detail: HOSTILE },
  [`${AT}/hotspots?limit=500`]: { items: [{ fq_name: HOSTILE, risk_score: 20 }] },
  [`${AT}/coupling`]: { avg_instability: 0.4, modules: [] },
  [`${AT}/clones`]: { total_functions_analyzed: 4, exact_clone_groups: [], near_clone_pairs: [] },
  [`${AT}/call-cycles`]: { total_cycles: 1, cycles: [] },
  "/repos/r1/snapshots/s0/overview": { total_symbols: 5, total_edges: 2, total_modules: 1 },
  "/repos/r1/snapshots/s0/health-score": { overall: 80, grade: "B" },
  [`${AT}/docs`]: [{ id: 1, doc_type: "readme", title: HOSTILE, markdown: HOSTILE }],
  [`${AT}/ask`]: { answer_text: HOSTILE, confidence: "low", evidence: [], verification: [] },
  [`${AT}/dead-code`]: {
    unreachable_count: 1,
    total_symbols: 1,
    unreachable_functions: [dead],
    dead_imports: [{ source_file: HOSTILE, target: HOSTILE, line: 1 }],
  },
  [`${AT}/files`]: [{ id: 1, path: "src/app.py", size_bytes: 200 }],
  [`${AT}/hotspots?limit=50000`]: { items: [{ fq_name: HOSTILE, file_path: "src/app.py", risk_score: 20, commit_count: 2, cyclomatic_complexity: 3 }] },
  [`${AT}/symbols?limit=50&offset=0`]: { items: [symbol], total: 1, offset: 0, has_more: false },
  [`${AT}/symbols?limit=50&offset=0&kind=method`]: { items: [symbol], total: 1, offset: 0, has_more: false },
  [`${AT}/symbols?file_path=src%2Fapp.py&limit=500`]: { items: [symbol], total: 1, offset: 0, has_more: false },
  [`${AT}/symbols/a.b%2Fc`]: symbol,
  [`${AT}/symbols/a.b%2Fc/callers`]: { callers: [symbol], total: 1 },
  "/repos/r1/snapshots/s0/diff/s1": { added: [changed], removed: [], modified: [] },
  [`${AT}/overview`]: { total_symbols: 9, total_edges: 4, total_modules: 1, symbols_by_kind: { [HOSTILE]: 9 } },
  [`${AT}/health-score`]: { overall: 71.5, grade: "C", categories: [{ category: HOSTILE, score: 50 }] },
  [`${AT}/health`]: {
    summary: { error: 1 },
    findings: [{ rule_id: "R1", category: HOSTILE, severity: "error", file: HOSTILE, line: 1, message: HOSTILE }],
  },
};

const WEB = "http://127.0.0.1:3199";
const STATE = "e2e-state";
const move = (response, location, headers = {}) => {
  response.writeHead(302, { location, ...headers });
  response.end();
};

/** GitHub is set up and Google is not; this server also plays GitHub's consent page. */
function signInWithProvider(request, response, answer) {
  const url = new URL(request.url, "http://127.0.0.1:8799");
  if (url.pathname === "/auth/login")
    move(response, "http://127.0.0.1:8799/authorize", {
      "set-cookie": `eidos_oauth_state_github=${STATE}; Path=/; HttpOnly; SameSite=Lax`,
    });
  else if (url.pathname === "/authorize") move(response, `${WEB}/auth/github/callback?code=good&state=${STATE}`);
  else if (url.pathname === "/auth/callback") {
    const sameBrowser = request.headers.cookie === `eidos_oauth_state_github=${url.searchParams.get("state")}`;
    if (sameBrowser) answer(200, { access_token: TOKEN, user: { name: "E2E" } });
    else answer(400, { detail: "not started in this browser" });
  } else if (url.pathname === "/auth/google/login") answer(501, { detail: "Google OAuth not configured" });
  else return false;
  return true;
}

createServer((request, response) => {
  const answer = (status, body) => {
    response.writeHead(status, { "content-type": "application/json" });
    response.end(JSON.stringify(body));
  };
  if (request.method === "POST" && request.url === "/auth/login")
    return answer(200, { access_token: TOKEN, user: { name: "E2E" } });
  if (signInWithProvider(request, response, answer)) return;
  if (request.headers.authorization !== `Bearer ${TOKEN}`) return answer(401, { detail: "Not authenticated" });
  if (request.url === "/auth/me") return answer(200, { id: "u1", role: "admin" });
  if (request.url === "/repos") return answer(200, [repo]);
  if (request.url === "/repos/r1/status") return answer(200, { repo_id: "r1", name: HOSTILE, snapshots: [older, snapshot] });
  if (Object.hasOwn(report, request.url)) return answer(200, report[request.url]);
  return answer(404, { detail: "Not found" });
}).listen(8799, "127.0.0.1");
