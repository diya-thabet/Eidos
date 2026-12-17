import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { HealthSection } from "./health-section";

afterEach(cleanup);

const score = {
  overall: 65.3,
  grade: "D",
  categories: [{ category: "dead_code", score: 8.2 }],
} as never;

describe("HealthSection", () => {
  it("shows the score as a ring and each category as a bar of that length", () => {
    const { container } = render(<HealthSection score={score} waiting={false} />);

    expect(screen.getByText("65.3")).toBeTruthy();
    expect(screen.getByText("Grade D")).toBeTruthy();
    // the ring only repeats the number beside it
    expect(container.querySelector("svg")!.getAttribute("aria-hidden")).toBe("true");
    const [row] = within(screen.getByRole("list", { name: "Scores by category" })).getAllByRole("listitem");
    expect(row.textContent).toBe("dead code8.2");
    expect(row.querySelector<HTMLElement>("[style]")!.style.width).toBe("8.2%");
  });
});
