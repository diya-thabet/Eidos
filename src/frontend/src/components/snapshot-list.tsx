"use client";

import Link from "next/link";

import { type Snapshot, when } from "@/lib/api";

import { Badge, EmptyState, Loading } from "./kit";
import { RepoShell } from "./repo-screen";
import { SnapshotCompare } from "./snapshot-compare";
import { card, enter, secondary } from "./ui";
import { useSnapshots } from "./use-snapshots";

const TONES = new Map<string, "good" | "bad">([
  ["completed", "good"],
  ["failed", "bad"],
]);

type RowProps = {
  repoId: string;
  snapshot: Snapshot;
  deleting?: string;
  onDelete: (snapshot: Snapshot) => void;
};

function Row({ repoId, snapshot, deleting, onDelete }: RowProps) {
  const report = `/repos/${encodeURIComponent(repoId)}?snapshot=${encodeURIComponent(snapshot.id)}`;
  return (
    <li className={`${card} ${enter} flex flex-wrap items-center justify-between gap-2`}>
      <div>
        <h2 className="font-semibold break-all">{snapshot.id}</h2>
        <p className="text-sm text-muted">
          <Badge tone={TONES.get(snapshot.status) ?? "busy"}>{snapshot.status}</Badge> · {snapshot.file_count} files · {when(snapshot.created_at)}
        </p>
      </div>
      <div className="flex items-center gap-3">
        {snapshot.status === "completed" && (
          <Link href={report} className="underline" aria-label={`Report of ${snapshot.id}`}>
            Report
          </Link>
        )}
        <button
          className={secondary}
          onClick={() => onDelete(snapshot)}
          disabled={deleting !== undefined}
          aria-label={`Delete snapshot ${snapshot.id}`}
        >
          {deleting === snapshot.id ? "Deleting…" : "Delete"}
        </button>
      </div>
    </li>
  );
}

export function SnapshotList({ repoId }: { repoId: string }) {
  const { repo, status, failure, fail, remove, deleting } = useSnapshots(repoId);
  const finished = status?.snapshots.filter((snapshot) => snapshot.status === "completed") ?? [];

  return (
    <RepoShell repoId={repoId} title={`Snapshots of ${status?.name ?? "…"}`} failure={failure}>
      {!status && !failure && <Loading />}
      {finished.length > 1 && <SnapshotCompare repo={repo} finished={finished} onFailure={fail} />}
      {status?.snapshots.length === 0 && <EmptyState title="No snapshots yet">Start an analysis first.</EmptyState>}
      <ul aria-label="Snapshots" className="flex flex-col gap-3">
        {status?.snapshots.map((snapshot) => (
          <Row key={snapshot.id} repoId={repoId} snapshot={snapshot} deleting={deleting} onDelete={remove} />
        ))}
      </ul>
    </RepoShell>
  );
}
