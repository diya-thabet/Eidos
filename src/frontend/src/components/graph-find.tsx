import type { GraphNode } from "@/lib/graph-model";
import { plural } from "@/lib/plural";

import { field } from "./ui";

/** The most matches listed by name; the drawing keeps all of them bright. */
const LISTED = 20;

type Props = {
  /** What one circle stands for. */
  noun: string;
  text: string;
  matches: GraphNode[];
  onText: (text: string) => void;
  onPick: (id: string) => void;
};

export function GraphFind({ noun, text, matches, onText, onPick }: Props) {
  return (
    <div className="flex flex-col gap-1">
      <label className="flex flex-col gap-1">
        Find a {noun}
        <input type="search" className={field} value={text} onChange={(event) => onText(event.target.value)} />
      </label>
      {text && (
        <>
          <p>{plural(matches.length, "match", "matches")}</p>
          <ul className="flex flex-wrap gap-2">
            {matches.slice(0, LISTED).map((node) => (
              <li key={node.id}>
                <button type="button" className="break-all underline" onClick={() => onPick(node.id)}>
                  {node.id}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
