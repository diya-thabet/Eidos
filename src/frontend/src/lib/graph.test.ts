import { afterEach, describe, expect, it, vi } from "vitest";

import { heat, rollUp } from "./graph-heat";
import { layout } from "./graph-layout";
import { loadGraph, SYMBOL_PAGES } from "./graph-load";
import { joined, type GraphNode } from "./graph-model";
import { route } from "./graph-path";

afterEach(() => vi.unstubAllGlobals());

const node = (id: string, group = "g", size = 1): GraphNode => ({
  id,
  name: id,
  kind: "method",
  group,
  size,
});
const link = (from: string, to: string) => ({ from, to, type: "calls" });

describe("joined", () => {
  it("keeps only links whose two ends are shown", () => {
    const links = [link("a", "b"), link("a", "gone"), link("gone", "b")];

    expect(joined([node("a"), node("b")], links)).toEqual([link("a", "b")]);
  });
});

describe("route", () => {
  const links = [link("a", "b"), link("b", "c"), link("c", "d"), link("a", "x"), link("x", "d")];

  it("finds the shortest way between two symbols, in either direction", () => {
    expect(route(links, "a", "d")).toEqual(["a", "x", "d"]);
    expect(route(links, "d", "a")).toEqual(["d", "x", "a"]);
    expect(route(links, "a", "a")).toEqual(["a"]);
  });

  it("answers nothing when they are not connected", () => {
    expect(route(links, "a", "z")).toEqual([]);
  });
});

describe("heat", () => {
  const items = [
    { fq_name: "a", cyclomatic_complexity: 10, commit_count: 1, risk_score: 2 },
    { fq_name: "b", cyclomatic_complexity: 5, commit_count: 4, risk_score: 8 },
  ];

  it("scales each measure to the largest one", () => {
    expect([...heat(items, "complexity")]).toEqual([["a", 1], ["b", 0.5]]);
    expect([...heat(items, "churn")]).toEqual([["a", 0.25], ["b", 1]]);
    expect([...heat(items, "risk")]).toEqual([["a", 0.25], ["b", 1]]);
  });

  it("gives zero, not nothing, when every value is zero", () => {
    const still = [{ fq_name: "a", cyclomatic_complexity: 0, commit_count: 0, risk_score: 0 }];

    expect([...heat(still, "churn")]).toEqual([["a", 0]]);
  });
});

describe("rollUp", () => {
  const shares = new Map([
    ["app.User.save", 0.2],
    ["app.User.load", 0.9],
    ["app.UserList.add", 1],
    ["ns::Thing::run", 0.5],
  ]);

  it("gives a class or a module the figure of its hottest member", () => {
    const shown = rollUp(shares, ["app", "app.User", "app.User.save", "ns::Thing", "other"]);

    expect([...shown].sort()).toEqual([["app", 1], ["app.User", 0.9], ["app.User.save", 0.2], ["ns::Thing", 0.5]]);
  });
});

describe("layout", () => {
  const drawn = layout([node("a", "one", 4), node("b", "one"), node("c", "two")]);

  it("draws every node inside the circle of its group", () => {
    expect(drawn.nodes.map((c) => c.id).sort()).toEqual(["a", "b", "c"]);
    expect(drawn.groups.map((c) => c.id).sort()).toEqual(["one", "two"]);
    for (const circle of drawn.nodes) {
      const group = drawn.groups.find((g) => g.id === (circle.id === "c" ? "two" : "one"))!;
      expect(Math.hypot(circle.x - group.x, circle.y - group.y) + circle.r).toBeLessThanOrEqual(group.r + 1e-6);
    }
  });

  it("makes larger nodes larger", () => {
    const radius = (id: string) => drawn.nodes.find((c) => c.id === id)!.r;

    expect(radius("a")).toBeGreaterThan(radius("b"));
  });

  it("draws nothing for nothing", () => {
    expect(layout([])).toMatchObject({ nodes: [], groups: [] });
  });
});

const symbol = (fq_name: string, kind: string) => ({
  fq_name,
  name: fq_name,
  kind,
  namespace: "",
  file_path: "a.py",
  start_line: 1,
  end_line: 4,
});
const edge = (source_fq_name: string, target_fq_name: string, edge_type: string) => ({
  source_fq_name,
  target_fq_name,
  edge_type,
});

/** Answers each path with the rows given, a page at a time, as the API does. */
function serve(rows: Record<string, unknown[]>) {
  const known = new Map(Object.entries(rows));
  const asked: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    asked.push(path);
    const url = new URL(path, "http://x");
    const key = `${url.pathname.split("/").at(-1)}:${url.searchParams.get("kind") ?? url.searchParams.get("edge_type")}`;
    const all = known.get(key) ?? [];
    const offset = Number(url.searchParams.get("offset"));
    const limit = Number(url.searchParams.get("limit"));
    return Response.json({ items: all.slice(offset, offset + limit), total: all.length });
  });
  return asked;
}

describe("loadGraph", () => {
  it("asks the server for the kinds a view is about, not for a sample of everything", async () => {
    const asked = serve({
      "symbols:class": [symbol("A", "class"), symbol("B", "class")],
      "edges:inherits": [edge("A", "B", "inherits"), edge("A", "Object", "inherits")],
    });

    const graph = await loadGraph("at", "types");

    expect(graph.nodes.map((n) => [n.id, n.group, n.size])).toEqual([["A", "a.py", 4], ["B", "a.py", 4]]);
    expect(graph.links).toEqual([{ from: "A", to: "B", type: "inherits" }]);
    expect(graph.notes).toEqual([]);
    expect(asked.some((path) => path.includes("edge_type=calls"))).toBe(false);
  });

  it("shows only connected functions in the call view", async () => {
    serve({
      "symbols:method": [symbol("a", "method"), symbol("b", "method"), symbol("lonely", "method")],
      "edges:calls": [edge("a", "b", "calls")],
    });

    expect((await loadGraph("at", "calls")).nodes.map((n) => n.id)).toEqual(["a", "b"]);
  });

  it("reads page after page, then says what it left out", async () => {
    const many = Array.from({ length: SYMBOL_PAGES * 1000 + 7 }, (_, i) => symbol(`c${i}`, "class"));
    serve({ "symbols:class": many });

    const graph = await loadGraph("at", "types");

    expect(graph.nodes).toHaveLength(SYMBOL_PAGES * 1000);
    expect(graph.notes).toEqual([`${SYMBOL_PAGES * 1000} of ${SYMBOL_PAGES * 1000 + 7} class symbols shown`]);
  });

  it("reads far more links than symbols, since there are far more of them", async () => {
    serve({
      "symbols:method": [symbol("a", "method"), symbol("b", "method")],
      "edges:calls": Array.from({ length: 18_827 }, () => edge("a", "b", "calls")),
    });

    const graph = await loadGraph("at", "calls");

    expect(graph.notes).toEqual([]);
    // the same call made again is one line
    expect(graph.links).toEqual([{ from: "a", to: "b", type: "calls" }]);
  });

  it("builds the module view from coupling", async () => {
    vi.stubGlobal("fetch", async () =>
      Response.json({
        modules: [
          { name: "app.api", symbol_count: 9, depends_on: ["app.db"] },
          { name: "app.db", symbol_count: 1, depends_on: [] },
        ],
      }),
    );

    const graph = await loadGraph("at", "modules");

    expect(graph.nodes.map((n) => [n.id, n.name, n.size])).toEqual([["app.api", "api", 9], ["app.db", "db", 1]]);
    expect(graph.links).toEqual([{ from: "app.api", to: "app.db", type: "depends on" }]);
  });
});

describe("layout by folder", () => {
  const at = (file: string) => ({ file, start: 1, end: 2 });
  const drawn = layout([
    { ...node("a"), at: at("src/app/core/queue.py") },
    { ...node("b"), at: at("src/app/core/logs.py") },
    { ...node("c"), at: at("src/app/main.py") },
  ]);

  it("nests folders and files, joining a folder that only holds a folder", () => {
    expect(drawn.groups.map((g) => [g.id, g.label, g.parent]).sort()).toEqual([
      ["src/app", "src/app", ""],
      ["src/app/core", "core", "src/app"],
      ["src/app/core/logs.py", "logs.py", "src/app/core"],
      ["src/app/core/queue.py", "queue.py", "src/app/core"],
      ["src/app/main.py", "main.py", "src/app"],
    ]);
  });
});
