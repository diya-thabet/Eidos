import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Repositories } from "./repositories";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => ({ replace }) }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  replace.mockReset();
});

const repo = { id: "r1", name: "demo", url: "https://github.com/o/demo", default_branch: "main" };
const snapshot = { id: "s1", status: "running", progress_percent: 40, progress_message: "Parsing", file_count: 0 };

type Routes = Record<string, [number, unknown]>;

/** Answers by "METHOD path". */
function api(routes: Routes) {
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const [status, body] = routes[`${init?.method ?? "GET"} ${path}`] ?? [404, { detail: "no route" }];
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const listed: Routes = {
  "GET /api/repos": [200, [repo]],
  "GET /api/repos/r1/status": [200, { repo_id: "r1", name: "demo", snapshots: [snapshot] }],
};

describe("Repositories", () => {
  it("lists the repositories with the progress of the latest analysis", async () => {
    api(listed);
    render(<Repositories />);

    expect(await screen.findByRole("heading", { name: "demo" })).toBeTruthy();
    expect((await screen.findByRole("progressbar")).getAttribute("aria-valuenow")).toBe("40");
  });

  it("links to the report once an analysis has finished", async () => {
    const done = { ...snapshot, status: "completed" };
    api({ ...listed, "GET /api/repos/r1/status": [200, { repo_id: "r1", name: "demo", snapshots: [done] }] });
    render(<Repositories />);

    const link = await screen.findByRole("link", { name: "Report for demo" });
    expect(link.getAttribute("href")).toBe("/repos/r1");
  });

  it("goes to sign-in when the session is not accepted", async () => {
    api({ "GET /api/repos": [401, { detail: "Not authenticated" }] });
    render(<Repositories />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/login"));
  });

  it("shows a hostile name as text", async () => {
    const name = "<img src=x onerror=alert(1)>";
    api({ ...listed, "GET /api/repos": [200, [{ ...repo, name, url: "javascript:alert(1)" }]] });
    const { container } = render(<Repositories />);

    expect(await screen.findByRole("heading", { name })).toBeTruthy();
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector('a[href^="javascript"]')).toBeNull();
  });

  it("adds a repository", async () => {
    const fetched = api({ "GET /api/repos": [200, []], "POST /api/repos": [201, repo] });
    render(<Repositories />);
    await userEvent.type(await screen.findByLabelText("Name"), "demo");
    await userEvent.type(screen.getByLabelText("Git URL"), repo.url);
    await userEvent.click(screen.getByRole("button", { name: "Add repository" }));

    const sent = fetched.mock.calls.find(([path, init]) => path === "/api/repos" && init?.method === "POST");
    expect(JSON.parse(String(sent?.[1]?.body))).toMatchObject({ name: "demo", url: repo.url });
  });

  it("does not start a second analysis while one runs", async () => {
    api(listed);
    render(<Repositories />);
    await screen.findByRole("progressbar");
    expect(screen.getByRole("button", { name: "Analyse demo" }).hasAttribute("disabled")).toBe(true);
  });

  it("starts an analysis", async () => {
    const done = { ...snapshot, status: "completed" };
    const fetched = api({
      ...listed,
      "GET /api/repos/r1/status": [200, { repo_id: "r1", name: "demo", snapshots: [done] }],
      "POST /api/repos/r1/ingest": [202, { snapshot_id: "s2" }],
    });
    render(<Repositories />);
    await userEvent.click(await screen.findByRole("button", { name: "Analyse demo" }));

    expect(fetched.mock.calls.some(([path]) => path === "/api/repos/r1/ingest")).toBe(true);
  });

  it("deletes only after confirmation", async () => {
    const fetched = api({ ...listed, "DELETE /api/repos/r1": [204, null] });
    render(<Repositories />);
    const button = await screen.findByRole("button", { name: "Delete demo" });
    const deleted = () => fetched.mock.calls.some(([, init]) => init?.method === "DELETE");

    await userEvent.click(button);
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(deleted()).toBe(false);
    await userEvent.click(button);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await vi.waitFor(() => expect(deleted()).toBe(true));
  });
});
