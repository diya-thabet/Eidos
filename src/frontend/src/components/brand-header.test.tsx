import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { BrandHeader } from "./brand-header";

afterEach(cleanup);

describe("BrandHeader", () => {
  it("shows the Eidos eye, says who develops it, and leads home", () => {
    const { container } = render(<BrandHeader />);

    const home = screen.getByRole("link", { name: "Eidos developed by Althabet" });

    expect(home.getAttribute("href")).toBe("/");
    // the iris and pupil; the eye is decoration, since the words already say who
    expect(container.querySelectorAll("svg circle").length).toBeGreaterThan(2);
    expect(container.querySelector("svg")!.getAttribute("aria-hidden")).toBe("true");
  });
});
