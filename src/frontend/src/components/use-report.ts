"use client";

import { useEffect, useState } from "react";

import { api, type HealthReport, type HealthScore, type Overview, type RepoStatus, type Snapshot } from "@/lib/api";

import { useFailure } from "./use-failure";

export function latestFinished(snapshots: Snapshot[]): Snapshot | undefined {
  return snapshots
    .filter((snapshot) => snapshot.status === "completed")
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
}

type Report = {
  name?: string;
  snapshot?: Snapshot | null;
  overview?: Overview;
  score?: HealthScore;
  health?: HealthReport;
};

/** The newest finished analysis of a repository. Each part appears as soon as it arrives. */
export function useReport(repoId: string) {
  const [report, setReport] = useState<Report>({});
  const { failure, fail } = useFailure();

  useEffect(() => {
    // an id comes from the address bar: it stays one segment of the path
    const repo = `repos/${encodeURIComponent(repoId)}`;
    const add = (part: Report) => setReport((known) => ({ ...known, ...part }));

    async function load() {
      const status = await api<RepoStatus>(`${repo}/status`);
      const snapshot = latestFinished(status.snapshots) ?? null;
      add({ name: status.name, snapshot });
      if (!snapshot) return;
      const at = `${repo}/snapshots/${encodeURIComponent(snapshot.id)}`;
      // running the rules takes longest, so nothing else waits for it
      api<Overview>(`${at}/overview`).then((overview) => add({ overview }), fail);
      api<HealthScore>(`${at}/health-score`).then((score) => add({ score }), fail);
      api<HealthReport>(`${at}/health`, "POST").then((health) => add({ health }), fail);
    }
    load().catch(fail);
  }, [repoId, fail]);

  return { ...report, failure };
}
