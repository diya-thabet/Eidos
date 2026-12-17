export type Measure = "complexity" | "churn" | "risk";

type Figures = {
  fq_name: string;
  file_path?: string;
  cyclomatic_complexity: number;
  commit_count: number;
  risk_score: number;
};

const READ = new Map<Measure, (item: Figures) => number>([
  ["complexity", (item) => item.cyclomatic_complexity],
  ["churn", (item) => item.commit_count],
  ["risk", (item) => item.risk_score],
]);

/**
 * Each symbol's figure as a share of the largest, from 0 to 1. With `by: "file_path"` each file takes its
 * hottest function's.
 */
export function heat(items: Figures[], measure: Measure, by: "fq_name" | "file_path" = "fq_name"): Map<string, number> {
  const read = READ.get(measure)!;
  const most = items.reduce((highest, item) => Math.max(highest, read(item)), 0) || 1;
  const shares = new Map<string, number>();
  for (const item of items) {
    const name = by === "file_path" ? (item.file_path ?? "") : item.fq_name;
    shares.set(name, Math.max(read(item) / most, shares.get(name) ?? 0));
  }
  return shares;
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

/** Pale sand for low, deepening to red for high, so that only the hot spots call out. */
export const heatColour = (share: number) => {
  // most figures are far below the largest one; the root spreads them apart
  const heat = Math.sqrt(share);
  return `hsl(${Math.round(42 * (1 - heat))} ${Math.round(35 + 45 * heat)}% ${Math.round(72 - 27 * heat)}%)`;
};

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
