import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { GraphScreen } from "./graph-screen";

vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => ({ replace: vi.fn() }) }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const symbol = (fq_name: string, kind: string) => ({
  fq_name,
  name: fq_name.split(".").at(-1),
  kind,
  namespace: "src.app",
  file_path: "a.py",
  start_line: 1,
  end_line: 9,
});
const page = (items: unknown[]) => ({ items, total: items.length });

const link = (source: string, target: string, edge_type: string) => ({
  source_fq_name: source,
  target_fq_name: target,
  edge_type,
});

/** What the API answers, by the last part of the path and the kind or link type asked for. */
const ANSWERS = new Map<string, unknown>([
  ["status", { name: "demo", snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }] }],
  ["symbols:class", page([symbol("app.Base", "class"), symbol("app.User", "class")])],
  ["symbols:method", page([symbol("app.save", "method"), symbol("app.load", "method")])],
  ["edges:inherits", page([link("app.User", "app.Base", "inherits")])],
  ["edges:calls", page([link("app.save", "app.load", "calls")])],
  ["hotspots", { items: [{ fq_name: "app.User.save", file_path: "src/a.py", cyclomatic_complexity: 4, commit_count: 2, risk_score: 8 }] }],
  [
    "files",
    [
      { id: 1, path: "src/a.py", size_bytes: 900, language: "python", hash: "x" },
      { id: 2, path: "src/b.py", size_bytes: 100, language: "python", hash: "y" },
    ],
  ],
  ["symbols", page([symbol("app.save", "method")])],
  ["coupling", { modules: [{ name: "app.User", symbol_count: 2, depends_on: [] }] }],
]);

/** A reader who asks for less motion gets there at once, which is also what a test wants. */
const noMotion = () => vi.stubGlobal("matchMedia", () => ({ matches: false }));

function api() {
  noMotion();
  vi.stubGlobal("fetch", async (path: string) => {
    const url = new URL(path, "http://x");
    const asked = url.searchParams.get("kind") ?? url.searchParams.get("edge_type");
    const last = url.pathname.split("/").at(-1);
    return Response.json(ANSWERS.get(asked ? `${last}:${asked}` : last!) ?? page([]));
  });
}

const show = () => render(<GraphScreen repoId="r1" />);
const drawing = () => screen.findByRole("img", { name: /in circles/ });
const circle = (container: HTMLElement, id: string) => container.querySelector(`[data-node="${id}"]`)!;

/** The screen with the types view chosen: the map of functions is what it opens on. */
async function types() {
  const shown = show();
  await drawing();
  await userEvent.click(screen.getByRole("radio", { name: "Types" }));
  await screen.findByText("2 symbols, 1 connection");
  return shown;
}

/** The map of functions. */
async function functions() {
  const shown = show();
  await drawing();
  await userEvent.click(screen.getByRole("radio", { name: "Functions" }));
  await screen.findByRole("img", { name: /symbols in circles/ });
  return shown;
}

describe("GraphScreen", () => {
  it("opens on a map of every file, coloured by its hottest function", async () => {
    api();
    const { container } = show();

    await drawing();

    expect(screen.getByRole("radio", { name: "Map" })).toHaveProperty("checked", true);
    expect(screen.getByRole<HTMLSelectElement>("combobox", { name: "Colour by" }).value).toBe("risk");
    await vi.waitFor(() => expect(circle(container, "src/a.py").getAttribute("fill")).toMatch(/^hsl/));
    expect(circle(container, "src/b.py").getAttribute("fill")).toBe("#9ca3af");
    expect(screen.getByText("2 files, 1 grey")).toBeTruthy();
    expect(screen.getByRole("searchbox", { name: "Find a file" })).toBeTruthy();
  });

  it("lists the functions of a file that is clicked", async () => {
    api();
    const { container } = show();
    await drawing();

    await userEvent.click(circle(container, "src/a.py"));

    const details = screen.getByRole("region", { name: "Selected file" });
    expect(await within(details).findByRole("link", { name: "app.save" })).toBeTruthy();
    expect(within(details).getByRole("link", { name: "src/a.py" }).getAttribute("href")).toContain("/files?path=");
  });

  it("draws the types and how many there are", async () => {
    api();
    const { container } = await types();


    expect(circle(container, "app.User")).toBeTruthy();
    expect(screen.getByText("2 symbols, 1 connection")).toBeTruthy();
  });

  it("tells about a clicked symbol and draws its connections", async () => {
    api();
    const { container } = await types();

    await userEvent.click(circle(container, "app.User"));

    const details = screen.getByRole("region", { name: "Selected symbol" });
    expect(within(details).getByText("class in a.py, lines 1 to 9")).toBeTruthy();
    expect(within(details).getByText("1 connection")).toBeTruthy();
    expect(within(details).getByRole("link", { name: "app.User" }).getAttribute("href")).toBe(
      "/repos/r1/symbol?name=app.User",
    );
    expect(container.querySelectorAll("line")).toHaveLength(1);
  });

  it("finds symbols by name and picks one from the matches", async () => {
    api();
    const { container } = await types();

    await userEvent.type(screen.getByRole("searchbox", { name: "Find a symbol" }), "bas");

    expect(screen.getByText("1 match")).toBeTruthy();
    expect(circle(container, "app.User").getAttribute("opacity")).toBe("0.15");
    await userEvent.click(screen.getByRole("button", { name: "app.Base" }));
    expect(screen.getByRole("region", { name: "Selected symbol" })).toBeTruthy();
    expect(container.querySelectorAll("line")).toHaveLength(1);
  });

  it("shows the way between two symbols", async () => {
    api();
    show();
    await drawing();
    await userEvent.click(screen.getByRole("radio", { name: "Calls" }));
    await drawing();

    await userEvent.type(screen.getByRole("combobox", { name: "From" }), "app.load");
    await userEvent.type(screen.getByRole("combobox", { name: "To" }), "app.save");

    expect(screen.getByText("Connected through: app.load → app.save")).toBeTruthy();
  });

  it("says when two symbols are not connected", async () => {
    api();
    await types();

    await userEvent.type(screen.getByRole("combobox", { name: "From" }), "app.Base");
    await userEvent.type(screen.getByRole("combobox", { name: "To" }), "app.Base");
    expect(screen.getByText("Connected through: app.Base")).toBeTruthy();
    await userEvent.clear(screen.getByRole("combobox", { name: "To" }));
    await userEvent.type(screen.getByRole("combobox", { name: "To" }), "nowhere");

    expect(screen.queryByText(/Connected through/)).toBeNull();
    expect(screen.getByText("Choose two symbols shown in the graph.")).toBeTruthy();
  });

  it("colours by risk and marks what has no figure", async () => {
    api();
    const { container } = await types();
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Colour by" }), "kind");
    const plain = circle(container, "app.User").getAttribute("fill");

    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Colour by" }), "risk");

    expect(await screen.findByText(/Grey: no figure/)).toBeTruthy();
    expect(circle(container, "app.User").getAttribute("fill")).not.toBe(plain);
    expect(circle(container, "app.Base").getAttribute("fill")).toBe("#9ca3af");
  });

  it("colours a module by the hottest function inside it", async () => {
    api();
    const { container } = show();
    await drawing();
    await userEvent.click(screen.getByRole("radio", { name: "Modules" }));
    await screen.findByText("1 module, 0 connections");

    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Colour by" }), "risk");

    await screen.findByText(/Grey: no figure/);
    expect(circle(container, "app.User").getAttribute("fill")).toMatch(/^hsl/);
  });

  it("goes into a circle that is clicked and back out", async () => {
    api();
    const { container } = await functions();
    const image = await drawing();
    const whole = image.getAttribute("viewBox");

    await userEvent.click(container.querySelector('[data-group="a.py"]')!);
    expect(image.getAttribute("viewBox")).not.toBe(whole);
    expect(within(screen.getByRole("navigation", { name: "Zoomed into" })).getByRole("button", { name: "a.py" })).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Show all" }));

    expect(image.getAttribute("viewBox")).toBe(whole);
  });

  it("zooms with its buttons and the keyboard", async () => {
    api();
    show();
    const image = await drawing();
    const side = () => Number(image.getAttribute("viewBox")!.split(" ")[2]);

    await userEvent.click(screen.getByRole("button", { name: "Zoom in" }));
    expect(side()).toBeLessThan(1000);
    screen.getByRole("group", { name: /Code map/ }).focus();
    await userEvent.keyboard("--");

    expect(side()).toBeGreaterThan(1000);
  });

  it("names the files, and tells the whole path of what is under the pointer", async () => {
    api();
    const { container } = await functions();

    expect(screen.getByText("a.py", { selector: "text" })).toBeTruthy();
    await userEvent.hover(container.querySelector('[data-node="app.save"]')!);

    expect(screen.getByRole("tooltip").textContent).toBe("app.save");
  });

  it("counts modules as modules", async () => {
    api();
    show();
    await drawing();

    await userEvent.click(screen.getByRole("radio", { name: "Modules" }));

    expect(await screen.findByText("1 module, 0 connections")).toBeTruthy();
  });

  it("says when a view has nothing to draw", async () => {
    vi.stubGlobal("fetch", async (path: string) =>
      Response.json(
        path.endsWith("/status")
          ? { name: "demo", snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }] }
          : path.endsWith("/files")
            ? []
            : page([]),
      ),
    );
    show();

    expect(await screen.findByText("Nothing to draw in this view.")).toBeTruthy();
  });
});
