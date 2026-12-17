import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { Markdown } from "./markdown";

afterEach(cleanup);

const show = (text: string) => render(<Markdown text={text} />).container;

describe("Markdown", () => {
  it("formats headings, emphasis, lists, tables and code", () => {
    const container = show("# Title\n\n**bold**\n\n- one\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```\nx = 1\n```");

    // the page has its own h1
    expect(screen.getByRole("heading", { level: 2, name: "Title" })).toBeTruthy();
    expect(container.querySelector("strong")?.textContent).toBe("bold");
    expect(screen.getByRole("list")).toBeTruthy();
    expect(screen.getByRole("table")).toBeTruthy();
    expect(container.querySelector("pre code")?.textContent).toBe("x = 1");
  });

  it("shows raw HTML as the text it is", () => {
    const hostile = "<img src=x onerror=alert(1)><script>alert(2)</script>";
    const container = show(hostile);

    expect(container.querySelector("img, script")).toBeNull();
    expect(container.textContent).toContain("<script>alert(2)</script>");
  });

  it("makes no link and fetches no picture out of analysed text", () => {
    const container = show("[go](javascript:alert(1)) [out](https://evil.example) ![pic](https://evil.example/a.png)");

    expect(container.querySelector("a, img")).toBeNull();
    expect(container.textContent).toContain("go");
    expect(container.textContent).toContain("pic");
  });
});
