import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SnapshotList } from "./snapshot-list";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  router.replace.mockReset();
});

type Routes = Record<string, [number, unknown]>;

function api(routes: Routes) {
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const [status, body] = routes[`${init?.method ?? "GET"} ${path}`] ?? [404, { detail: "no route" }];
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const snapshot = (id: string, day: number, status = "completed") => ({
  id,
  status,
  file_count: day,
  created_at: `2026-01-0${day}T00:00:00Z`,
});
const all = [snapshot("old", 1), snapshot("new", 2), snapshot("broken", 3, "failed")];
const status = (snapshots: unknown[]): [number, unknown] => [200, { repo_id: "r1", name: "demo", snapshots }];
const change = (name: string) => ({ fq_name: name, kind: "method", file_path: "a.py", change: "" });
const listed: Routes = { "GET /api/repos/r1/status": status(all) };

const items = async () => within(await screen.findByRole("list", { name: "Snapshots" })).getAllByRole("listitem");

describe("SnapshotList", () => {
  it("lists every snapshot, newest first, with a report only for finished ones", async () => {
    api(listed);
    render(<SnapshotList repoId="r1" />);

    const rows = await items();
    expect(rows.map((row) => row.querySelector("h2")?.textContent)).toEqual(["broken", "new", "old"]);
    expect(rows[0].textContent).toContain("2026-01-03 00:00 UTC");
    expect(within(rows[0]).queryByRole("link")).toBeNull();
    expect(within(rows[1]).getByRole("link").getAttribute("href")).toBe("/repos/r1?snapshot=new");
  });

  it("keeps the repository's side bar, like every other screen of it", async () => {
    api(listed);
    render(<SnapshotList repoId="r1" />);

    await items();
    expect(screen.getByRole("navigation", { name: "Repository" })).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1, name: "Snapshots of demo" })).toBeTruthy();
  });

  it("deletes a snapshot only after the reader confirms", async () => {
    const fetched = api({ ...listed, "DELETE /api/repos/r1/snapshots/old": [204, null] });
    render(<SnapshotList repoId="r1" />);
    const button = await screen.findByRole("button", { name: "Delete snapshot old" });

    await userEvent.click(button);
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(fetched).toHaveBeenCalledTimes(1);

    await userEvent.click(button);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await waitFor(() => expect(fetched).toHaveBeenCalledTimes(3)); // the delete, then the list again
    expect(fetched.mock.calls[1]).toEqual(["/api/repos/r1/snapshots/old", expect.objectContaining({ method: "DELETE" })]);
  });

  it("compares the older of the two newest finished snapshots with the newer", async () => {
    api({
      ...listed,
      "GET /api/repos/r1/snapshots/old/diff/new": [
        200,
        { added: [change("a.fresh")], removed: [], modified: [change("a.edited")] },
      ],
    });
    render(<SnapshotList repoId="r1" />);

    await userEvent.click(await screen.findByRole("button", { name: "Compare" }));

    expect(await screen.findByText("1 added, 0 removed, 1 changed")).toBeTruthy();
    expect(screen.getByRole("list", { name: "Added" }).textContent).toContain("a.fresh");
    expect(screen.getByRole("list", { name: "Changed" }).textContent).toContain("a.edited");
  });

  it("compares the two snapshots the reader chooses", async () => {
    const fetched = api({
      "GET /api/repos/r1/status": status([...all, snapshot("mid", 4)]),
      "GET /api/repos/r1/snapshots/old/diff/mid": [200, { added: [], removed: [], modified: [] }],
    });
    render(<SnapshotList repoId="r1" />);

    await userEvent.selectOptions(await screen.findByLabelText("From"), "old");
    await userEvent.selectOptions(screen.getByLabelText("To"), "mid");
    await userEvent.click(screen.getByRole("button", { name: "Compare" }));

    expect(await screen.findByText("0 added, 0 removed, 0 changed")).toBeTruthy();
    expect(fetched.mock.calls.at(-1)?.[0]).toBe("/api/repos/r1/snapshots/old/diff/mid");
  });

  it("offers no comparison with fewer than two finished snapshots", async () => {
    api({ "GET /api/repos/r1/status": status([snapshot("only", 1)]) });
    render(<SnapshotList repoId="r1" />);

    await items();
    expect(screen.queryByRole("button", { name: "Compare" })).toBeNull();
  });

  it("says a delete is under way and takes no second one", async () => {
    const answer = vi.fn(async (path: string, init?: RequestInit) =>
      init?.method === "DELETE"
        ? new Promise<Response>(() => undefined) // a large snapshot takes a while
        : new Response(JSON.stringify(status(all)[1])),
    );
    vi.stubGlobal("fetch", answer);
    render(<SnapshotList repoId="r1" />);
    const button = await screen.findByRole("button", { name: "Delete snapshot old" });

    await userEvent.click(button);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));

    expect(button.textContent).toBe("Deleting…");
    expect((button as HTMLButtonElement).disabled).toBe(true);
  });

  it("shows why a delete was refused", async () => {
    api({ ...listed, "DELETE /api/repos/r1/snapshots/old": [403, { detail: "Not allowed" }] });
    render(<SnapshotList repoId="r1" />);

    await userEvent.click(await screen.findByRole("button", { name: "Delete snapshot old" }));
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Not allowed");
  });
});
