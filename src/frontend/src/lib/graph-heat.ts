export type Measure = "complexity" | "churn" | "risk";

type Figures = {
  fq_name: string;
  cyclomatic_complexity: number;
  commit_count: number;
  risk_score: number;
};

const READ = new Map<Measure, (item: Figures) => number>([
  ["complexity", (item) => item.cyclomatic_complexity],
  ["churn", (item) => item.commit_count],
  ["risk", (item) => item.risk_score],
]);

/** Each symbol's figure as a share of the largest, from 0 to 1. */
export function heat(items: Figures[], measure: Measure): Map<string, number> {
  const read = READ.get(measure)!;
  const most = items.reduce((highest, item) => Math.max(highest, read(item)), 0) || 1;
  return new Map(items.map((item) => [item.fq_name, read(item) / most]));
}

/** The name without its last part: "a.b.c" is held by "a.b", "a::b" by "a". */
const holder = (name: string) => name.slice(0, Math.max(name.lastIndexOf("."), name.lastIndexOf("::"), 0));

/**
 * Figures exist only for functions, so a class or a module shown takes its hottest member's.
 * Answers for the names shown that have a figure.
 */
export function rollUp(shares: Map<string, number>, shown: string[]): Map<string, number> {
  const hottest = new Map<string, number>();
  for (const [name, share] of shares) {
    for (let at = name; at; at = holder(at)) hottest.set(at, Math.max(share, hottest.get(at) ?? 0));
  }
  return new Map(shown.flatMap((id) => (hottest.has(id) ? [[id, hottest.get(id)!] as const] : [])));
}

export const NO_FIGURE = "#9ca3af";

/** Green for low, through amber, to red for high. */
export const heatColour = (share: number) => `hsl(${Math.round(120 * (1 - share))} 70% 45%)`;

/** Told apart by lightness as well as hue, and readable on ivory and on graphite. */
const KINDS = new Map([
  ["class", "#4a6450"],
  ["struct", "#4a6450"],
  ["module", "#4a6450"],
  ["interface", "#a97b2f"],
  ["enum", "#a4503c"],
  ["method", "#6f9273"],
  ["function", "#6f9273"],
  ["constructor", "#c2a15c"],
]);

export const kindColour = (kind: string) => KINDS.get(kind) ?? "#6b7280";
