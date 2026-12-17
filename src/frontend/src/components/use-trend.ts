"use client";

import { useEffect, useState } from "react";

import { api, type HealthScore, type Overview, type RepoStatus, type Snapshot } from "@/lib/api";

import { useFailure } from "./use-failure";
import { newestFirst } from "./use-snapshots";

/** As many analyses as fit side by side and load in reasonable time. */
const KEPT = 8;

export type Point = { id: string; at: string; values: number[] };
export const MEASURES = ["Files", "Symbols", "Connections", "Modules", "Health"];

async function measure(repo: string, snapshot: Snapshot): Promise<Point> {
  const of = `${repo}/snapshots/${snapshot.id}`;
  const [overview, health] = await Promise.all([
    api<Overview>(`${of}/overview`),
    api<HealthScore>(`${of}/health-score`),
  ]);
  const { total_symbols, total_edges, total_modules } = overview;
  const values = [snapshot.file_count, total_symbols, total_edges, total_modules, health.overall];
  return { id: snapshot.id, at: snapshot.created_at, values };
}

async function history(repo: string): Promise<Point[]> {
  const { snapshots } = await api<RepoStatus>(`${repo}/status`);
  const finished = snapshots.filter((each) => each.status === "completed").sort(newestFirst);
  return Promise.all(finished.slice(0, KEPT).reverse().map((each) => measure(repo, each)));
}

/** The last finished analyses of a repository, oldest first. */
export function useTrend(repoId: string) {
  const [points, setPoints] = useState<Point[]>();
  const { failure, fail } = useFailure();

  useEffect(() => {
    history(`repos/${encodeURIComponent(repoId)}`).then(setPoints, fail);
  }, [repoId, fail]);

  return { points, failure };
}
