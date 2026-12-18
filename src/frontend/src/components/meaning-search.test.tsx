import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SymbolList } from "./symbol-list";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(window.location.search),
}));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

const AT = "/api/repos/r1/snapshots/s1";
const HOSTILE = "<img src=x onerror=alert(1)>";

function api(meaning: () => [number, unknown]) {
  const fetched = vi.fn(async (path: string) => {
    if (path.includes("/search/meaning")) {
      const [status, body] = meaning();
      return new Response(JSON.stringify(body), { status });
    }
    if (path.includes("/symbols")) {
      return new Response(JSON.stringify({ items: [], total: 0, limit: 50, offset: 0, has_more: false }));
    }
    return new Response(
      JSON.stringify({ repo_id: "r1", name: "demo", snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }] }),
    );
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const hit = (name: string, line: number) => ({
  entity_type: "symbol",
  entity_id: name,
  title: `method: ${name}`,
  snippet: "",
  file_path: "src/queue.py",
  score: 0.8,
  metadata: { kind: "method", start_line: line, end_line: line + 4 },
});
const ready = (...hits: unknown[]): [number, unknown] => [200, { state: "ready", done: 9, total: 9, hits }];

async function ask(question: string) {
  render(<SymbolList repoId="r1" />);
  const box = await screen.findByRole("textbox", { name: /find by meaning/i });
  await userEvent.type(box, question);
  await userEvent.click(screen.getByRole("button", { name: "Find" }));
}

describe("find by meaning", () => {
  it("asks the server and lists what is closest, as text", async () => {
    const fetched = api(() => ready(hit("queue.run_next", 12), hit(HOSTILE, 30)));

    await ask("where do jobs wait?");

    const list = within(await screen.findByRole("list", { name: /closest/i }));
    expect(list.getAllByRole("link").map((each) => each.textContent)).toEqual(["queue.run_next", HOSTILE]);
    expect(list.getByText(/src\/queue\.py:12/)).toBeTruthy();
    expect(document.querySelector("img")).toBeNull();
    expect(fetched.mock.calls.some(([path]) => path === `${AT}/search/meaning?q=where+do+jobs+wait%3F&limit=20`)).toBe(true);
  });

  it("says how far the preparing is and finds nothing", async () => {
    api(() => [200, { state: "preparing", done: 40, total: 100, hits: [] }]);

    await ask("queue");

    expect(await screen.findByText(/40 of 100/)).toBeTruthy();
    expect(screen.queryByRole("list", { name: /closest/i })).toBeNull();
  });

  it("asks again when pressed again, because the answer changes while it prepares", async () => {
    let state: [number, unknown] = [200, { state: "preparing", done: 1, total: 2, hits: [] }];
    const fetched = api(() => state);
    await ask("queue");
    await screen.findByText(/1 of 2/);

    state = ready(hit("queue.run_next", 12));
    await userEvent.click(screen.getByRole("button", { name: "Find" }));

    expect(await screen.findByRole("list", { name: /closest/i })).toBeTruthy();
    expect(fetched.mock.calls.filter(([path]) => String(path).includes("/search/meaning"))).toHaveLength(2);
  });

  it("says when this server does not search by meaning", async () => {
    api(() => [200, { state: "unavailable", done: 0, total: 0, hits: [] }]);

    await ask("queue");

    expect(await screen.findByText(/not switched on/i)).toBeTruthy();
  });

  it("says so when nothing is close", async () => {
    api(() => ready());

    await ask("queue");

    expect(await screen.findByText(/nothing close/i)).toBeTruthy();
  });

  it("shows what went wrong", async () => {
    api(() => [500, { detail: "the database is away" }]);

    await ask("queue");

    expect((await screen.findByRole("alert")).textContent).toMatch(/database is away/);
  });
});
