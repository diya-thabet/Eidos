"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { api, type Repo, type RepoStatus, type Snapshot } from "@/lib/api";

import { Icon } from "./icons";
import { Badge } from "./kit";
import { card, enter, primary, problem, secondary } from "./ui";

const POLL_MS = 2000;

function isRunning(snapshot: Snapshot | undefined): boolean {
  return snapshot?.status === "pending" || snapshot?.status === "running";
}

/** The newest analysis of a repository, asked again while it is running. */
function useLatestSnapshot(repoId: string) {
  const [latest, setLatest] = useState<Snapshot>();
  const [round, setRound] = useState(0);
  const refresh = useCallback(() => setRound((n) => n + 1), []);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let gone = false;
    async function load() {
      const { snapshots } = await api<RepoStatus>(`repos/${repoId}/status`);
      if (gone) return;
      const newest = [...snapshots].sort((a, b) => b.created_at?.localeCompare(a.created_at ?? "") ?? 0)[0];
      setLatest(newest);
      if (isRunning(newest)) timer = setTimeout(load, POLL_MS);
    }
    // a failure here leaves the card without a status; the list itself reports sign-in problems
    load().catch(() => undefined);
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [repoId, round]);

  return { latest, refresh };
}

function statusOf(snapshot: Snapshot | undefined) {
  if (!snapshot) return { tone: "quiet", word: "New" } as const;
  if (snapshot.status === "failed") return { tone: "bad", word: "Failed" } as const;
  if (isRunning(snapshot)) return { tone: "busy", word: "Working" } as const;
  return { tone: "good", word: "Ready" } as const;
}

function Progress({ snapshot }: { snapshot: Snapshot }) {
  if (snapshot.status === "failed") {
    return <p className={problem}>Analysis failed: {snapshot.error_message}</p>;
  }
  if (!isRunning(snapshot)) return <p>Analysed: {snapshot.file_count} files</p>;
  return (
    <div>
      <div
        role="progressbar"
        aria-label="Analysis progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={snapshot.progress_percent}
        className="h-2 overflow-hidden rounded-full bg-line"
      >
        <div className="h-full rounded-full bg-accent motion-safe:transition-[width] motion-safe:duration-700" style={{ width: `${snapshot.progress_percent}%` }} />
      </div>
      <p className="text-sm">{snapshot.progress_message}</p>
    </div>
  );
}

export function RepositoryCard({ repo, onDelete }: { repo: Repo; onDelete: (repo: Repo) => void }) {
  const { latest, refresh } = useLatestSnapshot(repo.id);
  const [failure, setFailure] = useState("");

  async function analyse() {
    setFailure("");
    try {
      await api(`repos/${repo.id}/ingest`, "POST");
      refresh();
    } catch (error) {
      setFailure((error as Error).message);
    }
  }

  const status = statusOf(latest);
  return (
    <li className={`${card} ${enter} flex flex-col gap-3 hover:border-accent hover:shadow-md`}>
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-lg font-semibold break-all">{repo.name}</h2>
        <Badge tone={status.tone}>{status.word}</Badge>
      </div>
      {/* plain text: an address from the database is never made into a link */}
      <p className="text-sm break-all text-muted">
        {repo.url} ({repo.default_branch})
      </p>
      {latest ? <Progress snapshot={latest} /> : <p>Not analysed yet</p>}
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      <div className="mt-auto flex flex-wrap items-center gap-2 pt-1">
        {latest?.status === "completed" && (
          <Link
            href={`/repos/${encodeURIComponent(repo.id)}`}
            className={primary}
            aria-label={`Report for ${repo.name}`}
          >
            <Icon name="report" />
            Report
          </Link>
        )}
        <button
          className={secondary}
          onClick={analyse}
          disabled={isRunning(latest)}
          aria-label={`Analyse ${repo.name}`}
        >
          Analyse
        </button>
        <button className={`${secondary} ml-auto`} onClick={() => onDelete(repo)} aria-label={`Delete ${repo.name}`}>
          Delete
        </button>
      </div>
    </li>
  );
}
