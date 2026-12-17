import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AddRepository } from "./add-repository";
import { Repositories } from "./repositories";
import { ThemeSwitch } from "./theme-switch";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => router }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  delete document.documentElement.dataset.theme;
});

/** Answers by "METHOD path". */
function api(answers: Record<string, [number, unknown]>) {
  const known = new Map(Object.entries(answers));
  const fetched = vi.fn(async (path: string, init?: RequestInit) => {
    const [status, body] = known.get(`${init?.method ?? "GET"} ${path}`) ?? [404, { detail: "no route" }];
    return new Response(JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

describe("Branch list", () => {
  const listed: Record<string, [number, unknown]> = {
    "POST /api/repos/branches": [200, { branches: ["dev", "main"] }],
  };
  /** Types an address and moves on, as a reader does. */
  const enter = async (address: string) => {
    await userEvent.type(screen.getByLabelText("Git URL"), address);
    await userEvent.tab();
  };

  it("offers the remote's branches once the address is given, with main chosen", async () => {
    const fetched = api(listed);
    render(<AddRepository onAdded={() => undefined} />);

    await enter("https://example.com/r.git");

    expect(await screen.findByText("2 branches found")).toBeTruthy();
    const branch = screen.getByRole<HTMLSelectElement>("combobox", { name: "Branch" });
    expect([...branch.options].map((option) => option.value)).toEqual(["dev", "main"]);
    expect(branch.value).toBe("main");
    expect(JSON.parse(String(fetched.mock.calls[0][1]?.body))).toEqual({ url: "https://example.com/r.git" });
  });

  it("leaves the branch to be typed when the address gives none", async () => {
    api({ "POST /api/repos/branches": [200, { branches: [] }] });
    render(<AddRepository onAdded={() => undefined} />);

    await enter("https://example.com/r.git");

    expect(await screen.findByText("No branches found at that address")).toBeTruthy();
    expect(screen.getByRole<HTMLInputElement>("textbox", { name: "Branch" }).value).toBe("main");
  });

  it("asks nothing for what is not an address", async () => {
    const fetched = api(listed);
    render(<AddRepository onAdded={() => undefined} />);

    await enter("nonsense");

    expect(fetched).not.toHaveBeenCalled();
  });
});

describe("Sign-in switched off", () => {
  const home = (me: unknown): Record<string, [number, unknown]> => ({
    "GET /api/repos": [200, []],
    "GET /api/auth/me": [200, me],
  });

  it("offers no sign-out to the anonymous reader", async () => {
    api(home({ id: "anonymous" }));
    render(<Repositories />);

    await screen.findByText("No repositories yet");
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
  });

  it("offers it to someone signed in", async () => {
    api(home({ id: "u1" }));
    render(<Repositories />);
    expect(await screen.findByRole("button", { name: "Sign out" })).toBeTruthy();
  });
});

describe("ThemeSwitch", () => {
  it("applies the choice at once and remembers it", async () => {
    render(<ThemeSwitch initial="" />);

    await userEvent.selectOptions(screen.getByLabelText("Theme"), "dark");

    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(document.cookie).toContain("eidos_theme=dark");
  });

  it("goes back to the system's choice", async () => {
    document.documentElement.dataset.theme = "dark";
    render(<ThemeSwitch initial="dark" />);

    await userEvent.selectOptions(screen.getByLabelText("Theme"), "");

    expect(document.documentElement.dataset.theme).toBeUndefined();
    expect(document.cookie).not.toContain("eidos_theme=dark");
  });
});
