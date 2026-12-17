"use client";

import { HealthSection } from "./health-section";
import { OverviewSection } from "./overview-section";
import { RepoScreen } from "./repo-screen";
import { useReport } from "./use-report";

export function RepositoryReport({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const { name, snapshot, overview, score, health, failure } = useReport(repoId, wanted);

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure}
      title={name ?? "Report"}
    >
      {snapshot && overview && <OverviewSection overview={overview} files={snapshot.file_count} />}
      {snapshot && <HealthSection score={score} report={health} waiting={!failure} />}
    </RepoScreen>
  );
}
