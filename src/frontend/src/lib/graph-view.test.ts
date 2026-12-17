import { describe, expect, it } from "vitest";

import { apart, between, fit, viewBox, whole, zoomAt } from "./graph-view";

describe("the camera", () => {
  it("starts on the whole drawing", () => {
    expect(viewBox(whole(1000))).toBe("0 0 1000 1000");
  });

  it("fits a circle with a little room around it", () => {
    expect(fit({ id: "a", x: 300, y: 400, r: 100 })).toEqual({ x: 300, y: 400, size: 210 });
  });

  it("zooms around a point without moving it", () => {
    const from = whole(1000);
    const to = zoomAt(from, { x: 200, y: 700 }, 0.5);
    // where the point sits in the picture, as a share of its side
    const place = (view: typeof from) => [(200 - (view.x - view.size / 2)) / view.size, (700 - (view.y - view.size / 2)) / view.size];

    expect(to.size).toBe(500);
    expect(place(to)).toEqual(place(from));
  });

  it("does not zoom out past the whole drawing by much, nor in without end", () => {
    expect(zoomAt(whole(1000), { x: 0, y: 0 }, 100).size).toBe(1500);
    expect(zoomAt(whole(1000), { x: 0, y: 0 }, 0.00001).size).toBe(4);
  });

  it("flies from one view to another and arrives exactly", () => {
    const from = whole(1000);
    const to = { x: 100, y: 100, size: 10 };

    expect(between(from, to, 0)).toEqual(from);
    expect(between(from, to, 1)).toEqual(to);
    expect(between(from, to, 0.5).size).toBeCloseTo(100);
  });
});

describe("apart", () => {
  const label = (id: string, x: number, y: number, width: number) => ({ id, x, y, width });

  it("drops a name that would print over one already placed", () => {
    const kept = apart([label("outer", 0, 0, 60), label("inner", 5, 6, 60), label("beside", 100, 0, 60), label("below", 0, 20, 60)], 14);

    expect(kept.map((each) => each.id)).toEqual(["outer", "beside", "below"]);
  });
});
