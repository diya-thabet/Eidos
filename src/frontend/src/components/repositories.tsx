"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { ask } from "@/lib/ask";
import { api, type Repo } from "@/lib/api";

import { AddRepository } from "./add-repository";
import { EmptyState, Loading } from "./kit";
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
    if (!(await ask(`Delete ${repo.name} and everything analysed from it?`, "Delete"))) return;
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

type Me = { id: string; role?: string };
const ADMINS = new Set(["admin", "superadmin"]);

/** What the reader may do. With sign-in off the API calls everyone "anonymous": there is nothing to leave. */
function useReader() {
  const [me, setMe] = useState<Me>();
  useEffect(() => {
    api<Me>("auth/me").then(setMe, () => undefined);
  }, []);
  return { canSignOut: !!me && me.id !== "anonymous", isAdmin: ADMINS.has(me?.role ?? "") };
}

export function Repositories() {
  const { canSignOut, isAdmin } = useReader();
  const { repos, failure, load, remove, signOut } = useRepositories();

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-4 pt-8">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Repositories</h1>
          <p className="text-muted">Documentation and code health, taken from the code itself.</p>
        </div>
        <div className="flex items-center gap-3">
          {isAdmin && (
            <Link href="/admin/providers" className="underline">
              Model providers
            </Link>
          )}
          {canSignOut && (
            <button className={secondary} onClick={signOut}>
              Sign out
            </button>
          )}
        </div>
      </header>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {!repos && !failure && <Loading />}
      {repos?.length === 0 && <EmptyState title="No repositories yet">Add one below.</EmptyState>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {repos?.map((repo) => (
          <RepositoryCard key={repo.id} repo={repo} onDelete={remove} />
        ))}
      </ul>
      <section aria-labelledby="add" className="flex flex-col gap-3">
        <h2 id="add" className="text-xl font-semibold">
          Add a repository
        </h2>
        <AddRepository onAdded={load} />
      </section>
    </main>
  );
}
