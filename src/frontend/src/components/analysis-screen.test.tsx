import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AnalysisScreen } from "./analysis-screen";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const AT = "/api/repos/r1/snapshots/s1";
const status = {
  repo_id: "r1",
  name: "demo",
  snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }],
};

/** Answers the status and the analysis paths given. */
function api(answers: Record<string, unknown>) {
  const known = new Map(Object.entries({ ...answers, status }));
  const fetched = vi.fn(async (path: string) => {
    const body = known.get(path.endsWith("/status") ? "status" : path.replace(`${AT}/`, ""));
    return new Response(JSON.stringify(body ?? { detail: "broke" }), { status: body ? 200 : 500 });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const rows = async (table: string) =>
  within(await screen.findByRole("table", { name: table }))
    .getAllByRole("row")
    .slice(1)
    .map((row) => within(row).getAllByRole("cell").map((cell) => cell.textContent));

const show = (view: string) => render(<AnalysisScreen repoId="r1" view={view} />);
const symbol = { fq_name: "a.f", name: "f", kind: "method", file_path: "a.py", start_line: 3 };

describe("AnalysisScreen", () => {
  it("offers every analysis and starts with dead code", async () => {
    api({
      "dead-code": {
        unreachable_count: 1,
        total_symbols: 9,
        unreachable_functions: [symbol],
        unreachable_classes: [],
        unreachable_modules: [],
        dead_imports: [{ source_file: "a.py", target: "os", line: 1 }],
      },
    });
    show("");

    expect(await screen.findByText("1 of 9 symbols are never reached")).toBeTruthy();
    expect(await rows("Functions")).toEqual([["a.f", "a.py:3"]]);
    expect(await rows("Imports")).toEqual([["a.py:1", "os"]]);
    expect(screen.queryByRole("table", { name: "Classes" })).toBeNull();
    expect(screen.getByRole("link", { name: "a.f" }).getAttribute("href")).toBe("/repos/r1/symbol?name=a.f");
    for (const name of ["Coupling", "Dependencies", "Duplication", "Call cycles", "Hotspots"])
      expect(screen.getByRole("link", { name })).toBeTruthy();
  });

  it("shows coupling per module and the module cycles", async () => {
    api({
      coupling: {
        total_modules: 2,
        avg_instability: 0.5,
        avg_cohesion: 0.25,
        dependency_cycles: [["a", "b"]],
        modules: [{ name: "a", instability: 0.5, cohesion: 0.25, afferent_coupling: 1, efferent_coupling: 2 }],
      },
    });
    show("coupling");

    expect(await screen.findByText("2 modules, average instability 0.50, cohesion 0.25")).toBeTruthy();
    expect(await rows("Modules")).toEqual([["a", "0.50", "0.25", "1", "2"]]);
    expect(await rows("Module cycles")).toEqual([["a → b"]]);
  });

  it("shows dependencies with what is not pinned", async () => {
    const item = { name: "next", version: "16", ecosystem: "npm", file_path: "package.json" };
    api({ dependencies: { total: 1, items: [{ ...item, is_pinned: false, is_dev: true }] } });
    show("dependencies");

    expect(await screen.findByText("1 dependencies, 1 not pinned")).toBeTruthy();
    expect(await rows("Dependencies")).toEqual([["next", "16", "npm", "package.json", "not pinned, development"]]);
  });

  it("shows copied code, exact and near", async () => {
    const member = (name: string) => ({ ...symbol, fq_name: name, lines: 12 });
    api({
      clones: {
        total_functions_analyzed: 4,
        total_exact_clones: 2,
        total_near_clones: 1,
        exact_clone_groups: [{ fingerprint: "x", count: 2, members: [member("a.f"), member("b.f")] }],
        near_clone_pairs: [{ a: member("a.g"), b: member("b.g"), similarity: 0.91 }],
      },
    });
    show("clones");

    expect(await screen.findByText("4 functions compared: 2 exact copies, 1 near copies")).toBeTruthy();
    expect(await rows("Exact copies")).toEqual([
      ["1", "a.f", "12"],
      ["1", "b.f", "12"],
    ]);
    expect(await rows("Near copies")).toEqual([["a.g", "b.g", "91%"]]);
  });

  it("shows call cycles and recursion", async () => {
    api({
      "call-cycles": {
        total_cycles: 1,
        direct_recursion_count: 1,
        cycles: [{ cycle_path: ["a.f", "a.g", "a.f"], size: 2 }],
        direct_recursions: ["a.walk"],
      },
    });
    show("call-cycles");

    expect(await screen.findByText("1 cycles, 1 functions that call themselves")).toBeTruthy();
    expect(await rows("Cycles")).toEqual([["a.f → a.g → a.f", "2"]]);
    expect(await rows("Recursive")).toEqual([["a.walk"]]);
  });

  it("shows hotspots and contributors together", async () => {
    api({
      "hotspots?limit=500": { total: 1, items: [{ ...symbol, risk_score: 7.25, commit_count: 4, author_count: 2 }] },
      contributors: {
        total_authors: 1,
        contributors: [{ author: "Ada", commit_count: 4, symbol_count: 8, file_count: 2 }],
      },
    });
    show("hotspots");

    expect(await screen.findByText("1 hotspots, 1 contributors")).toBeTruthy();
    expect(await rows("Hotspots")).toEqual([["a.f", "7.3", "4", "2"]]);
    expect(await rows("Contributors")).toEqual([["Ada", "4", "8", "2"]]);
  });

  it("does not take a full page of hotspots for the whole count", async () => {
    const items = Array.from({ length: 500 }, (_, n) => ({ ...symbol, fq_name: `a.f${n}`, risk_score: 1 }));
    api({ "hotspots?limit=500": { total: 500, items }, contributors: { contributors: [] } });
    show("hotspots");

    expect(await screen.findByText("500 or more hotspots, 0 contributors")).toBeTruthy();
  });

  it("shows the first 100 rows and says how many more there are", async () => {
    const items = Array.from({ length: 103 }, (_, n) => ({ name: `d${n}`, is_pinned: true }));
    api({ dependencies: { total: 103, items } });
    show("dependencies");

    expect(await rows("Dependencies")).toHaveLength(100);
    expect(screen.getByText("and 3 more")).toBeTruthy();
  });

  it("shows hostile names as text", async () => {
    const name = "<img src=x onerror=alert(1)>";
    api({ dependencies: { total: 1, items: [{ name, is_pinned: true }] } });
    const { container } = show("dependencies");

    expect(await screen.findByRole("cell", { name })).toBeTruthy();
    expect(container.querySelector("img")).toBeNull();
  });

  it("shows why an analysis could not be loaded", async () => {
    api({});
    show("hotspots");
    expect((await screen.findByRole("alert")).textContent).toBe("broke");
  });
});
