// @vitest-environment jsdom
import { afterEach, describe, expect, it } from "vitest";

import { ask } from "./ask";

afterEach(() => document.body.replaceChildren());

const press = (name: string) => {
  const button = [...document.querySelectorAll("button")].find((each) => each.textContent === name)!;
  button.focus();
  button.click();
};

describe("ask", () => {
  it("answers yes only for the button that does it, and takes itself away", async () => {
    const answered = ask("Delete <b>demo</b>?", "Delete");
    // a name is text, never markup
    expect(document.querySelector("dialog p")!.textContent).toBe("Delete <b>demo</b>?");
    expect(document.querySelector("dialog b")).toBeNull();
    press("Delete");

    expect(await answered).toBe(true);
    expect(document.querySelector("dialog")).toBeNull();
  });

  it("gives the focus back to what asked", async () => {
    const asker = document.body.appendChild(document.createElement("button"));
    asker.focus();
    const answered = ask("Sure?", "Delete");
    press("Cancel");
    await answered;

    expect(document.activeElement).toBe(asker);
  });

  it("answers no when cancelled or closed with Escape", async () => {
    const cancelled = ask("Sure?", "Delete");
    press("Cancel");
    expect(await cancelled).toBe(false);

    const escaped = ask("Sure?", "Delete");
    document.querySelector("dialog")!.dispatchEvent(new Event("cancel"));
    expect(await escaped).toBe(false);
  });
});
