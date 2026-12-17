const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";
const press =
  "motion-safe:transition motion-safe:duration-200 motion-safe:hover:-translate-y-px motion-safe:active:translate-y-0 disabled:pointer-events-none disabled:opacity-60";
const button = `inline-flex items-center justify-center gap-2 rounded-lg font-medium ${focus} ${press}`;

/** Fades and rises into place when it first appears, for readers who want motion. */
export const enter =
  "motion-safe:transition motion-safe:duration-500 motion-safe:ease-out motion-safe:starting:translate-y-3 motion-safe:starting:opacity-0";
export const field = `w-full rounded-lg border border-ink/50 bg-surface px-3 py-2 motion-safe:transition-colors hover:border-accent ${focus}`;
export const primary = `${button} bg-brand px-4 py-2 text-ivory shadow-sm hover:shadow-md hover:brightness-110`;
export const secondary = `${button} border border-ink/50 px-3 py-1.5 hover:border-accent hover:bg-accent/10`;
export const card = "rounded-xl border border-line bg-surface p-5 shadow-sm";
export const problem = "text-red-700 dark:text-red-400";
export const cell = "border-b border-line py-2 pr-6 text-left";
export const hoverRow = "motion-safe:transition-colors hover:bg-accent/10";
export const tab =
  "inline-flex items-center gap-2 rounded-full border border-line px-3 py-1 text-sm text-ink motion-safe:transition-colors hover:border-accent aria-[current=page]:border-accent aria-[current=page]:bg-accent/20 aria-[current=page]:font-semibold";
/** How bad a finding's severity looks; anything else stays quiet. */
export const SEVERITY = new Map<string, "bad" | "busy">([
  ["critical", "bad"],
  ["error", "bad"],
  ["warning", "busy"],
]);
