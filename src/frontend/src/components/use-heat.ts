"use client";

import { useMemo } from "react";

import type { Hotspots } from "@/lib/api";
import { heat, type Measure } from "@/lib/graph-heat";
import { ALL_HOTSPOTS } from "@/lib/hotspot-page";

import { useLoad } from "./use-load";

/** Each symbol's share of the largest figure; nothing while colouring by kind. */
export function useHeat(at: string | undefined, measure: Measure | "kind", by?: "file_path") {
  const wanted = at && measure !== "kind" ? `${at}/${ALL_HOTSPOTS}` : undefined;
  const { data, failure } = useLoad<Hotspots>(wanted);
  const shares = useMemo(
    () => (data && measure !== "kind" ? heat(data.items, measure, by) : undefined),
    [data, measure, by],
  );
  return { shares, failure };
}
