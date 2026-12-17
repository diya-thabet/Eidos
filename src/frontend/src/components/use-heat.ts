"use client";

import { useMemo } from "react";

import type { Hotspots } from "@/lib/api";
import { heat, type Measure } from "@/lib/graph-heat";
import { HOTSPOTS } from "@/lib/hotspot-page";

import { useLoad } from "./use-load";

/** Each symbol's share of the largest figure; nothing while colouring by kind. */
export function useHeat(at: string | undefined, measure: Measure | "kind") {
  const wanted = at && measure !== "kind" ? `${at}/${HOTSPOTS}` : undefined;
  const { data, failure } = useLoad<Hotspots>(wanted);
  const shares = useMemo(
    () => (data && measure !== "kind" ? heat(data.items, measure) : undefined),
    [data, measure],
  );
  return { shares, failure };
}
