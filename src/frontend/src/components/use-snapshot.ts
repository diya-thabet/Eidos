"use client";

import type { RepoStatus } from "@/lib/api";

import { useLoad } from "./use-load";
import { pickSnapshot } from "./use-report";

/** The finished snapshot a screen reads from: the one asked for, or else the newest. */
export function useSnapshot(repoId: string, wanted?: string) {
  // an id comes from the address bar: it stays one segment of the path
  const repo = `repos/${encodeURIComponent(repoId)}`;
  const { data, failure } = useLoad<RepoStatus>(`${repo}/status`);
  const snapshot = data && (pickSnapshot(data.snapshots, wanted) ?? null);
  const at = snapshot ? `${repo}/snapshots/${encodeURIComponent(snapshot.id)}` : undefined;
  return { name: data?.name, snapshot, at, failure };
}
