"use client";

import { useCallback, useEffect, useState } from "react";

import { ask } from "@/lib/ask";
import { api, type RepoStatus, type Snapshot } from "@/lib/api";

import { useFailure } from "./use-failure";

export const newestFirst = (a: Snapshot, b: Snapshot) => b.created_at.localeCompare(a.created_at);

/** Every snapshot of a repository, newest first, and removing one. */
export function useSnapshots(repoId: string) {
  // an id comes from the address bar: it stays one segment of the path
  const repo = `repos/${encodeURIComponent(repoId)}`;
  const [status, setStatus] = useState<RepoStatus>();
  const [deleting, setDeleting] = useState<string>();
  const { failure, fail } = useFailure();

  const load = useCallback(
    () =>
      api<RepoStatus>(`${repo}/status`).then(
        (found) => setStatus({ ...found, snapshots: [...found.snapshots].sort(newestFirst) }),
        fail,
      ),
    [repo, fail],
  );

  useEffect(() => {
    void load();
  }, [load]);

  async function remove(snapshot: Snapshot) {
    if (!(await ask(`Delete snapshot ${snapshot.id} and everything analysed in it?`, "Delete"))) return;
    setDeleting(snapshot.id);
    try {
      await api(`${repo}/snapshots/${encodeURIComponent(snapshot.id)}`, "DELETE");
      await load();
    } catch (error) {
      fail(error);
    } finally {
      setDeleting(undefined);
    }
  }

  return { repo, status, failure, fail, remove, deleting };
}
