import type { GraphNode } from "@/lib/graph-model";

import { field } from "./ui";

export type Ends = { from: string; to: string };

type Props = {
  nodes: GraphNode[];
  ends: Ends;
  way: string[];
  onEnds: (ends: Ends) => void;
};

function answer(nodes: GraphNode[], { from, to }: Ends, way: string[]): string {
  if (!from && !to) return "";
  const shown = new Set(nodes.map((node) => node.id));
  if (!shown.has(from) || !shown.has(to)) return "Choose two symbols shown in the graph.";
  if (!way.length) return "These two are not connected in what is shown.";
  return `Connected through: ${way.join(" → ")}`;
}

/** How one symbol reaches another, whichever way the links point. */
export function GraphRoute({ nodes, ends, way, onEnds }: Props) {
  return (
    <fieldset className="flex flex-wrap items-center gap-2">
      <legend>Path between two symbols</legend>
      {(["from", "to"] as const).map((end) => (
        <label key={end} className="flex items-center gap-2">
          {end === "from" ? "From" : "To"}
          <input
            list="graph-symbols"
            className={field}
            value={end === "from" ? ends.from : ends.to}
            onChange={(event) => onEnds({ ...ends, [end]: event.target.value })}
          />
        </label>
      ))}
      <datalist id="graph-symbols">
        {nodes.map((node) => (
          <option key={node.id} value={node.id} />
        ))}
      </datalist>
      <p className="w-full break-all">{answer(nodes, ends, way)}</p>
    </fieldset>
  );
}
