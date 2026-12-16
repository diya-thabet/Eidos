"use client";

import Link from "next/link";

import { HealthSection } from "./health-section";
import { OverviewSection } from "./overview-section";
import { problem } from "./ui";
import { useReport } from "./use-report";

export function RepositoryReport({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const { name, snapshot, overview, score, health, failure } = useReport(repoId, wanted);

  return (
    <main className="mx-auto flex max-w-4xl flex-col gap-4 p-4">
      <nav className="flex gap-4">
        <Link href="/" className="underline">
          All repositories
        </Link>
        <Link href={`/repos/${encodeURIComponent(repoId)}/snapshots`} className="underline">
          Snapshots
        </Link>
      </nav>
      <h1 className="text-2xl font-bold break-all">{name ?? "Report"}</h1>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {snapshot === undefined && !failure && <p>Loading…</p>}
      {snapshot === null && <p>No finished analysis yet. Start one from the list of repositories.</p>}
      {snapshot && overview && <OverviewSection overview={overview} files={snapshot.file_count} />}
      {snapshot && <HealthSection score={score} report={health} waiting={!failure} />}
    </main>
  );
}
