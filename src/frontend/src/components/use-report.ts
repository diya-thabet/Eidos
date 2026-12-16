"use client";

import { useEffect, useState } from "react";

import { api, type HealthReport, type HealthScore, type Overview, type RepoStatus, type Snapshot } from "@/lib/api";

import { useFailure } from "./use-failure";
import { newestFirst } from "./use-snapshots";

/** The finished snapshot asked for by id, or else the newest finished one. */
export function pickSnapshot(snapshots: Snapshot[], wanted?: string): Snapshot | undefined {
  const finished = snapshots.filter((snapshot) => snapshot.status === "completed").sort(newestFirst);
  return finished.find((snapshot) => snapshot.id === wanted) ?? finished[0];
}

type Report = {
  name?: string;
  snapshot?: Snapshot | null;
  overview?: Overview;
  score?: HealthScore;
  health?: HealthReport;
};

/** One finished analysis of a repository. Each part appears as soon as it arrives. */
export function useReport(repoId: string, wanted?: string) {
  const [report, setReport] = useState<Report>({});
  const { failure, fail } = useFailure();

  useEffect(() => {
    // an id comes from the address bar: it stays one segment of the path
    const repo = `repos/${encodeURIComponent(repoId)}`;
    const add = (part: Report) => setReport((known) => ({ ...known, ...part }));

    async function load() {
      const status = await api<RepoStatus>(`${repo}/status`);
      const snapshot = pickSnapshot(status.snapshots, wanted) ?? null;
      add({ name: status.name, snapshot });
      if (!snapshot) return;
      const at = `${repo}/snapshots/${encodeURIComponent(snapshot.id)}`;
      // running the rules takes longest, so nothing else waits for it
      api<Overview>(`${at}/overview`).then((overview) => add({ overview }), fail);
      api<HealthScore>(`${at}/health-score`).then((score) => add({ score }), fail);
      api<HealthReport>(`${at}/health`, "POST").then((health) => add({ health }), fail);
    }
    load().catch(fail);
  }, [repoId, wanted, fail]);

  return { ...report, failure };
}
