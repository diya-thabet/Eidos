import { VIEWS, type View } from "@/lib/graph-load";
import type { Measure } from "@/lib/graph-heat";

import { card, field, tab } from "./ui";

export type Colouring = Measure | "kind";

const VIEW_NAMES = new Map<View, string>([
  ["map", "Map"],
  ["functions", "Functions"],
  ["types", "Types"],
  ["calls", "Calls"],
  ["modules", "Modules"],
  ["all", "All"],
]);

const COLOURINGS: [Colouring, string][] = [
  ["kind", "Kind"],
  ["complexity", "Complexity"],
  ["churn", "Churn"],
  ["risk", "Risk"],
];

type Props = {
  view: View;
  colouring: Colouring;
  onView: (view: View) => void;
  onColouring: (colouring: Colouring) => void;
};

export function GraphControls({ view, colouring, onView, onColouring }: Props) {
  return (
    <div className={`${card} flex flex-wrap items-center gap-4 py-3`}>
      <fieldset className="flex flex-wrap gap-2">
        <legend className="sr-only">View</legend>
        {VIEWS.map((name) => (
          <label key={name} className={`${tab} cursor-pointer has-checked:border-accent has-checked:bg-accent/20 has-checked:font-semibold has-focus-visible:outline-2 has-focus-visible:outline-accent`}>
            <input type="radio" className="sr-only" name="view" checked={view === name} onChange={() => onView(name)} />
            {VIEW_NAMES.get(name)}
          </label>
        ))}
      </fieldset>
      <label className="flex items-center gap-2 whitespace-nowrap">
        Colour by
        <select
          className={field}
          value={colouring}
          onChange={(event) => onColouring(event.target.value as Colouring)}
        >
          {COLOURINGS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
