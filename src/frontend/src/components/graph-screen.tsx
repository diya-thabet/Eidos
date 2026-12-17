"use client";

import { useState } from "react";

import type { View } from "@/lib/graph-load";

import { GraphControls, type Colouring } from "./graph-controls";
import { GraphExplorer } from "./graph-explorer";
import { GraphNotices } from "./graph-notices";
import { RepoScreen } from "./repo-screen";
import { useGraph } from "./use-graph";
import { useHeat } from "./use-heat";
import { useSnapshot } from "./use-snapshot";

const NOUNS = new Map<View, "file" | "module">([
  ["map", "file"],
  ["modules", "module"],
]);

export function GraphScreen({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const [view, setView] = useState<View>("map");
  const [colouring, setColouring] = useState<Colouring>("risk");
  const { graph, failure: graphFailure } = useGraph(at, view);
  const { shares, failure: heatFailure } = useHeat(at, colouring, view === "map" ? "file_path" : undefined);
  const broke = failure || graphFailure || heatFailure;

  return (
    <RepoScreen repoId={repoId} wanted={wanted} snapshot={snapshot} failure={broke} title="Graph">
      <GraphControls view={view} colouring={colouring} onView={setView} onColouring={setColouring} />
      <GraphNotices waiting={Boolean(at && !graph && !broke)} graph={graph} coloured={Boolean(shares)} />
      {graph && graph.nodes.length > 0 && (
        <GraphExplorer
          key={view}
          repoId={repoId}
          wanted={wanted}
          graph={graph}
          noun={NOUNS.get(view) ?? "symbol"}
          shares={shares}
        />
      )}
    </RepoScreen>
  );
}
