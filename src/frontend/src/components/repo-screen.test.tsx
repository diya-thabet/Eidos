import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RepoScreen } from "./repo-screen";

const path = vi.hoisted(() => ({ value: "/repos/r1" }));
vi.mock("next/navigation", () => ({ usePathname: () => path.value }));

afterEach(cleanup);

function current(at: string) {
  path.value = at;
  render(
    <RepoScreen repoId="r1" title="Demo" failure="">
      body
    </RepoScreen>,
  );
  const nav = within(screen.getByRole("navigation", { name: "Repository" }));
  return nav.getAllByRole("link").filter((link) => link.getAttribute("aria-current") === "page");
}

describe("RepoScreen", () => {
  it.each([
    ["/repos/r1", "Report"],
    ["/repos/r1/graph", "Graph"],
    ["/repos/r1/symbol", "Symbols"],
    ["/repos/r1/docs", "Documents"],
  ])("marks where the reader is at %s", (at, label) => {
    expect(current(at).map((link) => link.textContent)).toEqual([label]);
  });

  it("offers the way back and keeps the chosen analysis in its links", () => {
    path.value = "/repos/r1";
    render(
      <RepoScreen repoId="r1" title="Demo" wanted="s1" failure="">
        body
      </RepoScreen>,
    );

    expect(screen.getByRole("link", { name: "All repositories" }).getAttribute("href")).toBe("/");
    expect(screen.getByRole("link", { name: "Graph" }).getAttribute("href")).toContain("snapshot=s1");
    expect(screen.getByRole("heading", { level: 1, name: "Demo" })).toBeTruthy();
  });

  it("offers a way on when something went wrong", () => {
    path.value = "/repos/nope";
    render(
      <RepoScreen repoId="nope" title="Report" failure="Repo not found">
        {null}
      </RepoScreen>,
    );

    expect(screen.getByRole("link", { name: "Back to your repositories" }).getAttribute("href")).toBe("/");
  });
});
