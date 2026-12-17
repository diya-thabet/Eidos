import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ProvidersScreen } from "./providers-screen";
import { Repositories } from "./repositories";
import { RiskScreen } from "./risk-screen";
import { TrendsScreen } from "./trends-screen";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const HOSTILE = "<img src=x onerror=alert(1)>";

/** Answers by "METHOD path"; anything unknown fails with "broke". */
function api(answers: Record<string, unknown>) {
  const known = new Map(Object.entries(answers));
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const body = known.get(`${init?.method ?? "GET"} ${path}`);
    return new Response(JSON.stringify(body ?? { detail: "broke" }), { status: body ? 200 : 500 });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const snapshot = (id: string, day: string, status = "completed") => ({
  id,
  status,
  file_count: Number(day),
  created_at: `2026-01-${day}T10:00:00`,
});
const repo = (...snapshots: unknown[]) => ({ repo_id: "r1", name: "demo", snapshots });

describe("RiskScreen", () => {
  const at = "GET /api/repos/r1/snapshots/s1";

  it("draws the five measures and lists what was counted", async () => {
    api({
      "GET /api/repos/r1/status": repo(snapshot("s1", "01")),
      [`${at}/hotspots?limit=500`]: { items: [{ risk_score: 50 }] },
      [`${at}/dead-code`]: { total_symbols: 10, unreachable_count: 1 },
      [`${at}/coupling`]: { avg_instability: 0.2 },
      [`${at}/clones`]: { total_functions_analyzed: 5, exact_clone_groups: [], near_clone_pairs: [] },
      [`${at}/call-cycles`]: { total_cycles: 0 },
    });
    render(<RiskScreen repoId="r1" />);

    const list = await screen.findByRole("list", { name: "Risk measures" });
    expect(within(list).getAllByRole("listitem")).toHaveLength(5);
    expect(list.textContent).toContain("Hotspots: 20 of 100 (warn), 1 high-risk functions");
    // each measure also as a bar of that length
    expect(list.querySelector<HTMLElement>("[style]")!.style.width).toBe("20%");
    expect(screen.getByRole("img", { name: "Risk radar; the same numbers are listed below" })).toBeTruthy();
  });

  it("says why when an analysis fails", async () => {
    api({ "GET /api/repos/r1/status": repo(snapshot("s1", "01")) });
    render(<RiskScreen repoId="r1" />);
    expect((await screen.findByRole("alert")).textContent).toBe("broke");
  });
});

describe("TrendsScreen", () => {
  const measured = (id: string, symbols: number, overall: number) => ({
    [`GET /api/repos/r1/snapshots/${id}/overview`]: { total_symbols: symbols, total_edges: 2, total_modules: 1 },
    [`GET /api/repos/r1/snapshots/${id}/health-score`]: { overall, grade: "B" },
  });

  it("lists the finished analyses, oldest first, with how each number moved", async () => {
    const fetched = api({
      "GET /api/repos/r1/status": repo(snapshot("s2", "02"), snapshot("s1", "01"), snapshot("s3", "03", "failed")),
      ...measured("s1", 10, 70),
      ...measured("s2", 14, 65),
    });
    render(<TrendsScreen repoId="r1" />);

    const rows = within(await screen.findByRole("table", { name: "Analyses over time" })).getAllByRole("row");
    expect(rows.slice(1).map((row) => row.textContent)).toEqual([
      "2026-01-01 10:00 UTC11021" + "70",
      "2026-01-02 10:00 UTC21421" + "65",
    ]);
    expect(screen.getByRole("img", { name: "Symbols: 10 to 14" })).toBeTruthy();
    expect(screen.getByRole("img", { name: "Health: 70 to 65" })).toBeTruthy();
    expect(fetched.mock.calls.some(([path]) => String(path).includes("s3/"))).toBe(false);
  });

  it("keeps the last eight", async () => {
    const days = ["01", "02", "03", "04", "05", "06", "07", "08", "09"];
    api({
      "GET /api/repos/r1/status": repo(...days.map((day) => snapshot(`s${day}`, day))),
      ...Object.assign({}, ...days.map((day) => measured(`s${day}`, Number(day), 50))),
    });
    render(<TrendsScreen repoId="r1" />);

    expect(await screen.findByRole("img", { name: "Symbols: 2 to 9" })).toBeTruthy();
  });

  it("says a trend needs two analyses", async () => {
    api({ "GET /api/repos/r1/status": repo(snapshot("s1", "01")), ...measured("s1", 10, 70) });
    render(<TrendsScreen repoId="r1" />);

    expect(await screen.findByText("Analyse the repository again to see how these change.")).toBeTruthy();
    expect(screen.queryByRole("img")).toBeNull();
  });
});

describe("ProvidersScreen", () => {
  const provider = {
    id: "p1",
    name: "Local",
    base_url: "http://llm.test/v1",
    default_model: "tiny",
    is_default: false,
    has_api_key: true,
    skip_tls_verify: false,
  };
  const listed = { "GET /api/admin/llm-providers": [provider] };
  const sent = (fetched: ReturnType<typeof api>, method: string) => {
    const call = fetched.mock.calls.find(([, init]) => init?.method === method);
    return call && { path: call[0], body: call[1]?.body ? JSON.parse(String(call[1].body)) : undefined };
  };

  it("adds a provider and keeps the key off the page", async () => {
    const fetched = api({ ...listed, "POST /api/admin/llm-providers": provider });
    const { container } = render(<ProvidersScreen />);
    await screen.findByText("Local");

    await userEvent.type(screen.getByLabelText("Name"), "Other");
    await userEvent.type(screen.getByLabelText("Base URL"), "http://other.test/v1");
    await userEvent.type(screen.getByLabelText("API key"), "fake-key");
    expect(screen.getByLabelText("API key").getAttribute("type")).toBe("password");
    await userEvent.click(screen.getByRole("button", { name: "Add provider" }));

    await vi.waitFor(() => expect(screen.getByLabelText("API key")).toHaveProperty("value", ""));
    expect(sent(fetched, "POST")?.body).toEqual({
      name: "Other",
      base_url: "http://other.test/v1",
      api_key: "fake-key",
      default_model: "",
      skip_tls_verify: false,
    });
    expect(container.innerHTML).not.toContain("fake-key");
  });

  it("tests a connection and shows the remote server's words as text", async () => {
    api({ ...listed, "POST /api/admin/llm-providers/p1/test": { status: "error", detail: HOSTILE } });
    const { container } = render(<ProvidersScreen />);

    await userEvent.click(await screen.findByRole("button", { name: "Test Local" }));

    expect(await screen.findByText(`Failed: ${HOSTILE}`)).toBeTruthy();
    expect(container.querySelector("img")).toBeNull();
  });

  it("reports the models of a working connection", async () => {
    api({ ...listed, "POST /api/admin/llm-providers/p1/test": { status: "ok", models: ["a", "b"] } });
    render(<ProvidersScreen />);
    await userEvent.click(await screen.findByRole("button", { name: "Test Local" }));
    expect(await screen.findByText("Connected, 2 models")).toBeTruthy();
  });

  it("makes one the default", async () => {
    const fetched = api({ ...listed, "POST /api/admin/llm-providers/p1/set-default": provider });
    render(<ProvidersScreen />);
    await userEvent.click(await screen.findByRole("button", { name: "Use by default: Local" }));
    await vi.waitFor(() => expect(sent(fetched, "POST")?.path).toBe("/api/admin/llm-providers/p1/set-default"));
  });

  it("deletes only after a yes", async () => {
    const fetched = api({ ...listed, "DELETE /api/admin/llm-providers/p1": {} });
    render(<ProvidersScreen />);
    const remove = await screen.findByRole("button", { name: "Delete Local" });

    await userEvent.click(remove);
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(sent(fetched, "DELETE")).toBeUndefined();

    await userEvent.click(remove);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await vi.waitFor(() => expect(sent(fetched, "DELETE")?.path).toBe("/api/admin/llm-providers/p1"));
  });

  const edit = async () => {
    await userEvent.click(await screen.findByRole("button", { name: "Edit Local" }));
    return within(screen.getByRole("form", { name: "Edit Local" }));
  };

  it("saves a change without touching the stored key", async () => {
    const fetched = api({ ...listed, "PATCH /api/admin/llm-providers/p1": provider });
    render(<ProvidersScreen />);
    const form = await edit();

    expect(form.getByLabelText("API key")).toHaveProperty("value", "");
    expect(form.getByText("A key is stored. Leave empty to keep it.")).toBeTruthy();
    await userEvent.clear(form.getByLabelText("Name"));
    await userEvent.type(form.getByLabelText("Name"), "Renamed");
    await userEvent.click(form.getByRole("button", { name: "Save" }));

    await vi.waitFor(() => expect(screen.queryByRole("form", { name: "Edit Local" })).toBeNull());
    expect(sent(fetched, "PATCH")?.body).toEqual({
      name: "Renamed",
      base_url: "http://llm.test/v1",
      default_model: "tiny",
      skip_tls_verify: false,
    });
  });

  it("sends a new key only when one is typed", async () => {
    const fetched = api({ ...listed, "PATCH /api/admin/llm-providers/p1": provider });
    const { container } = render(<ProvidersScreen />);
    const form = await edit();

    await userEvent.type(form.getByLabelText("API key"), "fake-new-key");
    await userEvent.click(form.getByRole("button", { name: "Save" }));

    await vi.waitFor(() => expect(screen.queryByRole("form", { name: "Edit Local" })).toBeNull());
    expect(sent(fetched, "PATCH")?.body.api_key).toBe("fake-new-key");
    expect(container.innerHTML).not.toContain("fake-new-key");
  });

  it("warns that a new address needs the key again", async () => {
    api(listed);
    render(<ProvidersScreen />);
    const form = await edit();
    expect(form.getByText("Changing the address removes the stored key: enter it again.")).toBeTruthy();
  });

  it.each([
    [{ response: HOSTILE }, `Reply: ${HOSTILE}`],
    [{ error: HOSTILE }, `Failed: ${HOSTILE}`],
  ])("sends a test prompt to that provider and shows %o as text", async (answer, shown) => {
    const fetched = api({ ...listed, "POST /api/admin/llm-providers/chat": answer });
    const { container } = render(<ProvidersScreen />);

    await userEvent.type(await screen.findByLabelText("Test prompt for Local"), "hello");
    await userEvent.click(screen.getByRole("button", { name: "Send to Local" }));

    expect(await screen.findByText(shown)).toBeTruthy();
    expect(sent(fetched, "POST")?.body).toEqual({ message: "hello", provider_id: "p1" });
    expect(container.querySelector("img")).toBeNull();
  });

  it("says why someone who is no administrator sees nothing", async () => {
    api({});
    render(<ProvidersScreen />);
    expect((await screen.findByRole("alert")).textContent).toBe("broke");
    expect(screen.queryByRole("button", { name: "Add provider" })).toBeNull();
  });
});

describe("Link to model providers", () => {
  const home = (me: unknown) => ({ "GET /api/repos": [], "GET /api/auth/me": me });

  it("is offered to an administrator", async () => {
    api(home({ id: "u1", role: "admin" }));
    render(<Repositories />);
    expect((await screen.findByRole("link", { name: "Model providers" })).getAttribute("href")).toBe(
      "/admin/providers",
    );
  });

  it("is not offered to anyone else", async () => {
    api(home({ id: "u1", role: "user" }));
    render(<Repositories />);
    await screen.findByRole("button", { name: "Sign out" });
    expect(screen.queryByRole("link", { name: "Model providers" })).toBeNull();
  });
});
