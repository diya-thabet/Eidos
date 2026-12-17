"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { api, type Repo } from "@/lib/api";

import { AddRepository } from "./add-repository";
import { RepositoryCard } from "./repository-card";
import { problem, secondary } from "./ui";
import { useFailure } from "./use-failure";

/** The list, and what can go wrong with it. */
function useRepositories() {
  const router = useRouter();
  const [repos, setRepos] = useState<Repo[]>();
  const { failure, fail } = useFailure();

  const load = useCallback(() => api<Repo[]>("repos").then(setRepos).catch(fail), [fail]);

  useEffect(() => {
    void load();
  }, [load]);

  async function remove(repo: Repo) {
    if (!confirm(`Delete ${repo.name} and everything analysed from it?`)) return;
    try {
      await api(`repos/${repo.id}`, "DELETE");
      await load();
    } catch (error) {
      fail(error);
    }
  }

  async function signOut() {
    await api("auth/logout", "POST").catch(() => undefined);
    router.replace("/login");
  }

  return { repos, failure, load, remove, signOut };
}

/** With sign-in switched off the API answers everyone as "anonymous", and there is nothing to leave. */
function useCanSignOut() {
  const [can, setCan] = useState(false);
  useEffect(() => {
    api<{ id: string }>("auth/me").then(
      (me) => setCan(me.id !== "anonymous"),
      () => undefined,
    );
  }, []);
  return can;
}

export function Repositories() {
  const canSignOut = useCanSignOut();
  const { repos, failure, load, remove, signOut } = useRepositories();

  return (
    <main className="mx-auto flex max-w-4xl flex-col gap-4 p-4">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Repositories</h1>
        {canSignOut && (
          <button className={secondary} onClick={signOut}>
            Sign out
          </button>
        )}
      </header>
      <AddRepository onAdded={load} />
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {!repos && !failure && <p>Loading…</p>}
      {repos?.length === 0 && <p>No repositories yet. Add one above.</p>}
      <ul className="flex flex-col gap-3">
        {repos?.map((repo) => (
          <RepositoryCard key={repo.id} repo={repo} onDelete={remove} />
        ))}
      </ul>
    </main>
  );
}
