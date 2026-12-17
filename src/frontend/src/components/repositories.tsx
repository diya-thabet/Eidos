"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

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
    <main className="mx-auto flex max-w-4xl flex-col gap-4 p-4">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Repositories</h1>
        {canSignOut && (
          <button className={secondary} onClick={signOut}>
            Sign out
          </button>
        )}
      </header>
      {isAdmin && (
        <Link href="/admin/providers" className="self-start underline">
          Model providers
        </Link>
      )}
      <AddRepository onAdded={load} />
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {!repos && !failure && <Loading />}
      {repos?.length === 0 && <EmptyState title="No repositories yet">Add one above.</EmptyState>}
      <ul className="flex flex-col gap-3">
        {repos?.map((repo) => (
          <RepositoryCard key={repo.id} repo={repo} onDelete={remove} />
        ))}
      </ul>
    </main>
  );
}
