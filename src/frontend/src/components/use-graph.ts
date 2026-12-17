"use client";

import { useEffect, useState } from "react";

import { loadGraph, type View } from "@/lib/graph-load";
import type { Graph } from "@/lib/graph-model";

import { useFailure } from "./use-failure";

/** One view of one snapshot's graph, once all of its pages are in. */
export function useGraph(at: string | undefined, view: View) {
  const [loaded, setLoaded] = useState<{ of: string; graph: Graph }>();
  const { failure, fail } = useFailure();
  const of = at && `${at}/${view}`;

  useEffect(() => {
    if (at && of) loadGraph(at, view).then((graph) => setLoaded({ of, graph }), fail);
  }, [at, of, view, fail]);

  // the circles of another view are never shown under this one's name
  return { graph: loaded && loaded.of === of ? loaded.graph : undefined, failure };
}
