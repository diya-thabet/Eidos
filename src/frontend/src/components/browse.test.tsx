import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { FileBrowser } from "./file-browser";
import { SymbolList } from "./symbol-list";
import { SymbolView } from "./symbol-view";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => router,
  useSearchParams: () => new URLSearchParams(window.location.search),
}));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  router.replace.mockReset();
  window.history.replaceState(null, "", "/");
});

function api(routes: Record<string, [number, unknown]>) {
  const known = new Map(Object.entries(routes));
  const fetched = vi.fn(async (path: string) => {
    const [status, body] = known.get(path) ?? [404, { detail: `no route ${path}` }];
    return new Response(JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const AT = "/api/repos/r1/snapshots/s1";
const HOSTILE = "<img src=x onerror=alert(1)>";
const status: [number, unknown] = [
  200,
  { repo_id: "r1", name: "demo", snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }] },
];
const symbol = (name: string, line: number, over: Record<string, unknown> = {}) => ({
  id: line,
  kind: "method",
  name,
  fq_name: `app.${name}`,
  file_path: "src/app.py",
  start_line: line,
  end_line: line + 1,
  signature: "",
  source_code: `def ${name}(): pass`,
  ...over,
});
const page = (items: unknown[], total = items.length, offset = 0) => [
  200,
  { items, total, limit: 50, offset, has_more: offset + items.length < total },
] as [number, unknown];
const files: [number, unknown] = [
  200,
  [{ path: "src/app.py" }, { path: "src/util/text.py" }, { path: "README.md" }, { path: HOSTILE }],
];
const names = async (label: string) =>
  within(await screen.findByRole("list", { name: label }))
    .getAllByRole("link")
    .map((link) => link.textContent);

describe("FileBrowser", () => {
  const routes = { "/api/repos/r1/status": status, [`${AT}/files`]: files };

  it("shows folders first, then files, of the top folder", async () => {
    api(routes);
    render(<FileBrowser repoId="r1" path="" />);

    expect(await names("Entries")).toEqual(["src/", HOSTILE, "README.md"]);
    expect(screen.getByRole("link", { name: "src/" }).getAttribute("href")).toBe("/repos/r1/files?path=src");
  });

  it("shows what is inside a folder", async () => {
    api(routes);
    render(<FileBrowser repoId="r1" path="src" />);
    expect(await names("Entries")).toEqual(["util/", "app.py"]);
  });

  it("shows the code of a file's symbols, as text", async () => {
    api({
      ...routes,
      [`${AT}/symbols?file_path=src%2Fapp.py&limit=500`]: page([
        symbol("run", 5, { source_code: HOSTILE }),
        symbol("empty", 9, { source_code: "" }),
      ]),
    });
    const { container } = render(<FileBrowser repoId="r1" path="src/app.py" />);

    expect(await screen.findByText(HOSTILE)).toBeTruthy();
    expect(screen.getByRole("link", { name: "app.run" }).getAttribute("href")).toBe(
      "/repos/r1/symbol?name=app.run",
    );
    expect(container.querySelector("img")).toBeNull();
  });

  it("says so when nothing was parsed in a file", async () => {
    api({ ...routes, [`${AT}/symbols?file_path=README.md&limit=500`]: page([]) });
    render(<FileBrowser repoId="r1" path="README.md" />);
    expect(await screen.findByText(/no symbols were found/i)).toBeTruthy();
  });
});

describe("SymbolList", () => {
  it("lists a page of symbols and moves to the next", async () => {
    api({
      "/api/repos/r1/status": status,
      [`${AT}/symbols?limit=50&offset=0`]: page([symbol("first", 1)], 51),
      [`${AT}/symbols?limit=50&offset=50`]: page([symbol("last", 2)], 51, 50),
    });
    render(<SymbolList repoId="r1" />);

    expect(await names("Symbols")).toEqual(["app.first"]);
    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    await waitFor(async () => expect(await names("Symbols")).toEqual(["app.last"]));
    expect(screen.getByText("51 to 51 of 51")).toBeTruthy();
  });

  it("narrows the list to one kind, from the first page", async () => {
    const fetched = api({
      "/api/repos/r1/status": status,
      [`${AT}/symbols?limit=50&offset=0`]: page([symbol("first", 1)]),
      [`${AT}/symbols?limit=50&offset=0&kind=class`]: page([symbol("Cart", 3, { kind: "class" })]),
    });
    render(<SymbolList repoId="r1" />);
    await screen.findByRole("list", { name: "Symbols" });

    await userEvent.selectOptions(screen.getByLabelText("Kind"), "class");

    await waitFor(async () => expect(await names("Symbols")).toEqual(["app.Cart"]));
    expect(fetched.mock.calls.at(-1)?.[0]).toBe(`${AT}/symbols?limit=50&offset=0&kind=class`);
  });
});

describe("SymbolList keeps the reader's place", () => {
  const routes = {
    "/api/repos/r1/status": status,
    [`${AT}/symbols?limit=50&offset=50&kind=class`]: page([symbol("Late", 4, { kind: "class" })], 51, 50),
    [`${AT}/symbols?limit=50&offset=0&kind=class`]: page([symbol("Early", 3, { kind: "class" })], 51),
  };

  it("starts where the address says", async () => {
    api(routes);
    window.history.replaceState(null, "", "/repos/r1/symbols?kind=class&offset=50");
    render(<SymbolList repoId="r1" />);

    expect(await names("Symbols")).toEqual(["app.Late"]);
    expect(screen.getByLabelText<HTMLSelectElement>("Kind").value).toBe("class");
  });

  it("follows the address when the side bar leads back to the whole list", async () => {
    api({ ...routes, [`${AT}/symbols?limit=50&offset=0`]: page([symbol("all", 1)]) });
    window.history.replaceState(null, "", "/repos/r1/symbols?kind=class&offset=50");
    const { rerender } = render(<SymbolList repoId="r1" />);
    await screen.findByRole("list", { name: "Symbols" });

    // the same screen stays mounted: only the address changes
    window.history.replaceState(null, "", "/repos/r1/symbols");
    rerender(<SymbolList repoId="r1" />);

    await waitFor(async () => expect(await names("Symbols")).toEqual(["app.all"]));
    expect(screen.getByLabelText<HTMLSelectElement>("Kind").value).toBe("");
  });

  it("writes the place into the address as the reader moves", async () => {
    api(routes);
    window.history.replaceState(null, "", "/repos/r1/symbols?kind=class&offset=50");
    render(<SymbolList repoId="r1" />);
    await screen.findByRole("list", { name: "Symbols" });

    await userEvent.click(screen.getByRole("button", { name: "Previous" }));

    expect(window.location.search).toBe("?kind=class");
  });
});

/** The view of `app.run`, called by these. */
function viewRun(callers: unknown[]) {
  api({
    "/api/repos/r1/status": status,
    [`${AT}/symbols/app.run`]: [200, symbol("run", 5)],
    [`${AT}/symbols/app.run/callers`]: [200, { callers, total: callers.length }],
  });
  render(<SymbolView repoId="r1" name="app.run" />);
}

describe("SymbolView", () => {
  it("shows the code and who calls it", async () => {
    viewRun([symbol("main", 1)]);

    expect(await screen.findByText("def run(): pass")).toBeTruthy();
    expect(await names("Callers")).toEqual(["app.main"]);
  });

  it("says so when nothing calls it", async () => {
    viewRun([]);
    expect(await screen.findByText("Nothing calls it.")).toBeTruthy();
  });

  it("keeps a name with slashes in one path segment", async () => {
    const fetched = api({ "/api/repos/r1/status": status });
    render(<SymbolView repoId="r1" name="../../admin" />);

    await screen.findByRole("alert");
    expect(fetched.mock.calls.map((call) => call[0])).toContain(`${AT}/symbols/..%2F..%2Fadmin`);
  });
});
