import type { Graph } from "@/lib/graph-model";
import { HOTSPOT_PAGE } from "@/lib/hotspot-page";

import { Loading } from "./kit";

type Props = { waiting: boolean; graph?: Graph; coloured: boolean };

/** What the reader should know before trusting the drawing. */
export function GraphNotices({ waiting, graph, coloured }: Props) {
  return (
    <>
      {waiting && <Loading label="Working…" />}
      {coloured && (
        <p className="text-sm text-muted">
          Green is low, red is high. A class or module takes its hottest method&apos;s figure. Grey: no figure, or not
          among the {HOTSPOT_PAGE} riskiest methods.
        </p>
      )}
      {graph?.notes.map((note) => <p key={note} className="text-sm text-muted">Too large to draw in full: {note}.</p>)}
      {graph?.nodes.length === 0 && <p className="text-sm text-muted">Nothing to draw in this view.</p>}
    </>
  );
}
