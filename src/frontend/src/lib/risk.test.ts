import { describe, expect, it } from "vitest";

import { risks } from "./risk";

const quiet = [
  { items: [] },
  { total_symbols: 0, unreachable_count: 0 },
  { avg_instability: 0 },
  { total_functions_analyzed: 0, exact_clone_groups: [], near_clone_pairs: [] },
  { total_cycles: 0 },
];

const member = (fq_name: string) => ({ fq_name });
const busy = [
  { items: [{ risk_score: 11 }, { risk_score: 40 }, { risk_score: 2 }] },
  { total_symbols: 200, unreachable_count: 70 },
  { avg_instability: 0.55 },
  {
    total_functions_analyzed: 20,
    exact_clone_groups: [{ members: [member("a"), member("b")] }],
    near_clone_pairs: [{ a: member("b"), b: member("c") }],
  },
  { total_cycles: 9 },
];

describe("risks", () => {
  it("is all clear for an empty analysis", () => {
    expect(risks(quiet).map((r) => [r.label, r.value, r.level])).toEqual([
      ["Hotspots", 0, "ok"],
      ["Dead code", 0, "ok"],
      ["Instability", 0, "ok"],
      ["Duplication", 0, "ok"],
      ["Cycles", 0, "ok"],
    ]);
  });

  it("scales each measure to 100 and says what it counted", () => {
    expect(risks(busy)).toEqual([
      { label: "Hotspots", value: 40, level: "warn", detail: "2 high-risk functions" },
      { label: "Dead code", value: 35, level: "bad", detail: "70 of 200 symbols never reached" },
      { label: "Instability", value: 55, level: "warn", detail: "55% average over modules" },
      // b is both an exact and a near copy, and is counted once
      { label: "Duplication", value: 15, level: "warn", detail: "3 of 20 functions have a copy" },
      { label: "Cycles", value: 100, level: "bad", detail: "9 call cycles" },
    ]);
  });
});

it("does not take a full page of hotspots for the whole count", () => {
  const full = { items: Array.from({ length: 500 }, () => ({ risk_score: 11 })) };
  expect(risks([full, ...quiet.slice(1)])[0].detail).toBe("500 or more high-risk functions");
});
