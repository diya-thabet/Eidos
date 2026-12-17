import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { Badge, EmptyState, Loading, Stat } from "./kit";

afterEach(cleanup);

describe("Loading", () => {
  it("says it is waiting, and draws placeholders that are only decoration", () => {
    const { container } = render(<Loading />);

    expect(screen.getByRole("status").textContent).toBe("Loading…");
    expect(container.querySelector("[aria-hidden=true]")).not.toBeNull();
  });
});

describe("Stat", () => {
  it("pairs a label with its number, the icon being decoration", () => {
    const { container } = render(
      <dl>
        <Stat label="Files" value={553} icon="files" />
      </dl>,
    );

    expect(screen.getByRole("term").textContent).toBe("Files");
    expect(screen.getByRole("definition").textContent).toBe("553");
    expect(container.querySelector("svg")!.getAttribute("aria-hidden")).toBe("true");
  });
});

describe("EmptyState", () => {
  it("says what is missing and what to do", () => {
    render(<EmptyState title="Nothing here yet">Add one above.</EmptyState>);

    expect(screen.getByText("Nothing here yet")).toBeTruthy();
    expect(screen.getByText("Add one above.")).toBeTruthy();
  });
});

describe("Badge", () => {
  it("says the status in words, the colour only helping", () => {
    render(<Badge tone="good">Analysed</Badge>);

    expect(screen.getByText("Analysed").className).toContain("green");
  });
});
