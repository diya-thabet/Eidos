import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { BrandHeader } from "./brand-header";

afterEach(cleanup);

describe("BrandHeader", () => {
  it("names the product and the company, and leads home", () => {
    const { container } = render(<BrandHeader />);

    const home = screen.getByRole("link", { name: "Eidos by Althabet" });

    expect(home.getAttribute("href")).toBe("/");
    // the mark is decoration: the words already say who
    expect(container.querySelector("svg")!.getAttribute("aria-hidden")).toBe("true");
  });
});
