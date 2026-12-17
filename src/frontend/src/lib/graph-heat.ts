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

export const NO_FIGURE = "#9ca3af";

/** Green for low, through amber, to red for high. */
export const heatColour = (share: number) => `hsl(${Math.round(120 * (1 - share))} 70% 45%)`;

const KINDS = new Map([
  ["class", "#2563eb"],
  ["struct", "#2563eb"],
  ["module", "#2563eb"],
  ["interface", "#7c3aed"],
  ["enum", "#dc2626"],
  ["method", "#15803d"],
  ["function", "#15803d"],
  ["constructor", "#a16207"],
]);

export const kindColour = (kind: string) => KINDS.get(kind) ?? "#6b7280";
