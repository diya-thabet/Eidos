import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RepositoryReport } from "./repository-report";

const replace = vi.fn();
const router = { replace }; // like Next, the same object on every render
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  replace.mockReset();
});

type Routes = Record<string, [number, unknown]>;

function api(routes: Routes) {
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const [status, body] = routes[`${init?.method ?? "GET"} ${path}`] ?? [404, { detail: "no route" }];
    return new Response(JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const snapshot = { id: "s2", status: "completed", file_count: 12, created_at: "2026-02-01T00:00:00Z" };
const older = { ...snapshot, id: "s1", created_at: "2026-01-01T00:00:00Z" };
const running = { ...snapshot, id: "s3", status: "running", created_at: "2026-03-01T00:00:00Z" };
const base = "/api/repos/r1/snapshots/s2";

const finding = (n: number, over: Record<string, unknown> = {}) => ({
  rule_id: "CX001",
  rule_name: "Complex",
  category: "complexity",
  severity: "warning",
  symbol: `a.f${n}`,
  file: "a.py",
  line: n,
  message: `Finding ${n}`,
  suggestion: "",
  ...over,
});

function routes(findings: unknown[] = [finding(1), finding(2, { category: "clean_code", severity: "error" })]): Routes {
  return {
    "GET /api/repos/r1/status": [200, { repo_id: "r1", name: "demo", snapshots: [older, running, snapshot] }],
    [`GET ${base}/overview`]: [
      200,
      { total_symbols: 40, total_edges: 55, total_modules: 3, symbols_by_kind: { method: 30, class: 10 } },
    ],
    [`GET ${base}/health-score`]: [
      200,
      { overall: 82.4, grade: "B", categories: [{ category: "maintainability", score: 75 }] },
    ],
    [`POST ${base}/health`]: [200, { findings, summary: { error: 1, warning: 1 } }],
  };
}

const row = async (name: RegExp) => (await screen.findByRole("row", { name })).textContent;

describe("RepositoryReport", () => {
  it("shows the newest finished analysis, not the one still running", async () => {
    api(routes());
    render(<RepositoryReport repoId="r1" />);

    expect(await screen.findByRole("heading", { name: "demo" })).toBeTruthy();
    expect(await screen.findByText("40")).toBeTruthy();
    expect(await row(/method/)).toContain("30");
  });

  it("shows the snapshot asked for instead of the newest", async () => {
    const fetched = api(routes());
    render(<RepositoryReport repoId="r1" wanted="s1" />);

    await waitFor(() =>
      expect(fetched.mock.calls.map((call) => call[0])).toContain("/api/repos/r1/snapshots/s1/overview"),
    );
  });

  it("shows one score with its grade and the counts by severity", async () => {
    api(routes());
    render(<RepositoryReport repoId="r1" />);

    expect(await screen.findByText("82.4")).toBeTruthy();
    expect(screen.getByText("Grade B")).toBeTruthy();
    expect(await screen.findByText("1 errors, 1 warnings, 0 notes")).toBeTruthy();
  });

  it("counts the findings in each category, the largest first", async () => {
    api(routes([finding(1), finding(2), finding(3, { category: "clean_code" })]));
    render(<RepositoryReport repoId="r1" />);

    const table = await screen.findByRole("table", { name: "Findings by category" });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((r) => r.textContent)).toEqual(["complexity2", "clean code1"]);
  });

  it("lists the first 50 findings and says how many more there are", async () => {
    api(routes(Array.from({ length: 53 }, (_, n) => finding(n + 1))));
    render(<RepositoryReport repoId="r1" />);

    const list = await screen.findByRole("list", { name: "Findings" });
    expect(within(list).getAllByRole("listitem")).toHaveLength(50);
    expect(screen.getByText("and 3 more")).toBeTruthy();
  });

  it("gives no file or line to a finding that has none", async () => {
    api(routes([finding(1, { file: "", line: 0 })]));
    render(<RepositoryReport repoId="r1" />);

    const list = await screen.findByRole("list", { name: "Findings" });
    expect(list.textContent).toBe("Finding 1warning · CX001");
  });

  it("shows hostile finding text as text", async () => {
    const message = "<img src=x onerror=alert(1)>";
    api(routes([finding(1, { message, file: "javascript:alert(1)" })]));
    const { container } = render(<RepositoryReport repoId="r1" />);

    expect(await screen.findByText(message)).toBeTruthy();
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector('a[href^="javascript"]')).toBeNull();
  });

  it("says so when nothing has been analysed yet", async () => {
    const fetched = api({
      "GET /api/repos/r1/status": [200, { repo_id: "r1", name: "demo", snapshots: [running] }],
    });
    render(<RepositoryReport repoId="r1" />);

    expect(await screen.findByText(/no finished analysis/i)).toBeTruthy();
    expect(fetched).toHaveBeenCalledTimes(1);
  });

  it("shows why a part could not be loaded", async () => {
    api({ ...routes(), [`POST ${base}/health`]: [500, { detail: "rules broke" }] });
    render(<RepositoryReport repoId="r1" />);

    expect((await screen.findByRole("alert")).textContent).toBe("rules broke");
    expect(await screen.findByText("82.4")).toBeTruthy();
  });

  it("goes to sign-in when the session is not accepted", async () => {
    api({ "GET /api/repos/r1/status": [401, { detail: "Not authenticated" }] });
    render(<RepositoryReport repoId="r1" />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/login"));
  });

  it("keeps an id from the address inside one path segment", async () => {
    const fetched = api({});
    render(<RepositoryReport repoId="../admin" />);
    await screen.findByRole("alert");
    expect(fetched.mock.calls[0][0]).toBe("/api/repos/..%2Fadmin/status");
  });
});
