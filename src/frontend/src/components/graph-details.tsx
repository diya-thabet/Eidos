import type { GraphNode } from "@/lib/graph-model";
import { plural } from "@/lib/plural";

import { SymbolLink } from "./symbol-link";
import { card } from "./ui";

type Props = { repoId: string; wanted?: string; node: GraphNode; connections: number };

export function GraphDetails({ repoId, wanted, node, connections }: Props) {
  const { at } = node;
  return (
    <section aria-label="Selected symbol" className={card}>
      {at ? <SymbolLink repoId={repoId} wanted={wanted} name={node.id} /> : <strong>{node.id}</strong>}
      <p>{at ? `${node.kind} in ${at.file}, lines ${at.start} to ${at.end}` : node.kind}</p>
      <p>{plural(connections, "connection")}</p>
    </section>
  );
}
