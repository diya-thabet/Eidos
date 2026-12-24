import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AskScreen } from "./ask-screen";
import { DocsScreen } from "./docs-screen";
import { ReviewScreen } from "./review-screen";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const AT = "/api/repos/r1/snapshots/s1";
const HOSTILE = "<img src=x onerror=alert(1)>";
const status = {
  repo_id: "r1",
  name: "demo",
  snapshots: [{ id: "s1", status: "completed", created_at: "2026-01-01" }],
};

/** Answers by "METHOD path"; anything unknown fails with "broke". */
function api(answers: Record<string, unknown>) {
  const known = new Map(Object.entries({ "GET /api/repos/r1/status": status, ...answers }));
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const body = known.get(`${init?.method ?? "GET"} ${path}`);
    return new Response(JSON.stringify(body ?? { detail: "broke" }), { status: body ? 200 : 500 });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

const sent = (fetched: ReturnType<typeof api>) => JSON.parse(String(fetched.mock.calls.at(-1)?.[1]?.body));
const press = async (name: string) => {
  const button = await screen.findByRole("button", { name });
  await vi.waitFor(() => expect((button as HTMLButtonElement).disabled).toBe(false));
  await userEvent.click(button);
};

describe("AskScreen", () => {
  it("shows the answer with its evidence, as text", async () => {
    const fetched = api({
      [`POST ${AT}/ask`]: {
        answer_text: HOSTILE,
        confidence: "medium",
        evidence: [{ file_path: "a.py", symbol_fq_name: "a.f", start_line: 3, end_line: 9 }],
        verification: [{ description: "Open a.py", how_to_verify: "read it" }],
      },
    });
    const { container } = render(<AskScreen repoId="r1" />);

    await userEvent.type(await screen.findByLabelText("Question"), "who calls f?");
    await press("Ask");

    expect(await screen.findByText(HOSTILE)).toBeTruthy();
    expect(screen.getByText("Confidence: medium")).toBeTruthy();
    expect(screen.getByRole("link", { name: "a.f" }).getAttribute("href")).toBe("/repos/r1/symbol?name=a.f");
    expect(screen.getByRole("list", { name: "How to check it" }).textContent).toContain("Open a.py");
    expect(container.querySelector("img")).toBeNull();
    expect(sent(fetched)).toEqual({ question: "who calls f?" });
  });

  it("shows no empty lists when there is nothing to list", async () => {
    api({ [`POST ${AT}/ask`]: { answer_text: "Nothing named f", confidence: "low", evidence: [], verification: [] } });
    render(<AskScreen repoId="r1" />);

    await userEvent.type(await screen.findByLabelText("Question"), "who calls f?");
    await press("Ask");

    expect(await screen.findByText("Nothing named f")).toBeTruthy();
    expect(screen.queryByRole("list")).toBeNull();
  });

  it("asks nothing for an empty question", async () => {
    const fetched = api({});
    render(<AskScreen repoId="r1" />);
    await press("Ask");
    expect(fetched).toHaveBeenCalledTimes(1);
  });

  it("shows why it could not answer", async () => {
    api({});
    render(<AskScreen repoId="r1" />);
    await userEvent.type(await screen.findByLabelText("Question"), "why?");
    await press("Ask");
    expect((await screen.findByRole("alert")).textContent).toBe("broke");
  });
});

describe("ReviewScreen", () => {
  it("reviews the pasted change", async () => {
    const fetched = api({
      [`POST ${AT}/review`]: {
        risk_score: 62,
        risk_level: "high",
        files_changed: ["a.py"],
        findings: [{ severity: "warning", title: HOSTILE, description: "d", file_path: "a.py", line: 2 }],
        impacted_symbols: [{ fq_name: "a.g", file_path: "a.py", start_line: 9, distance: 1 }],
      },
    });
    const { container } = render(<ReviewScreen repoId="r1" />);

    await userEvent.type(await screen.findByLabelText("Unified diff"), "+x = 1");
    await press("Review");

    expect(await screen.findByText("Risk 62 of 100 (high), 1 files changed")).toBeTruthy();
    expect(screen.getByRole("list", { name: "Findings" }).textContent).toContain(HOSTILE);
    expect(within(screen.getByRole("list", { name: "Also affected" })).getByRole("link").textContent).toBe("a.g");
    expect(container.querySelector("img")).toBeNull();
    expect(sent(fetched)).toEqual({ diff: "+x = 1" });
  });
});

describe("DocsScreen", () => {
  const doc = { id: 1, doc_type: "readme", title: "Readme", markdown: `# ${HOSTILE}` };

  it("lists the documents and shows the one chosen, as text", async () => {
    api({ [`GET ${AT}/docs`]: [doc, { ...doc, id: 2, title: "Modules", markdown: "## Modules" }] });
    const { container } = render(<DocsScreen repoId="r1" />);

    const list = await screen.findByLabelText("Document");
    expect(screen.queryByRole("region")).toBeNull();

    await userEvent.selectOptions(list, "Readme");
    expect(screen.getByRole("region", { name: "Readme" }).textContent).toBe(HOSTILE);
    await userEvent.selectOptions(list, "Modules");
    expect(screen.getByRole("region", { name: "Modules" }).textContent).toBe("Modules");
    expect(container.querySelector("img")).toBeNull();
  });

  it("generates them when there are none, then lists them", async () => {
    let documents: unknown[] = [];
    const fetched = vi.fn(async (path: string, init?: RequestInit) => {
      if (init?.method === "POST") documents = [doc];
      const body = path.endsWith("/status") ? status : init?.method === "POST" ? { total: 1 } : documents;
      return new Response(JSON.stringify(body));
    });
    vi.stubGlobal("fetch", fetched);
    render(<DocsScreen repoId="r1" />);

    expect(await screen.findByText("No documents yet")).toBeTruthy();
    await press("Generate documents");
    expect(await screen.findByRole("option", { name: "Readme" })).toBeTruthy();
  });
});
