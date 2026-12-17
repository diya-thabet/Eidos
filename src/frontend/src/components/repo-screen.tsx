import Link from "next/link";
import type { ReactNode } from "react";

import { screen } from "@/lib/links";

import { problem } from "./ui";

type Props = {
  repoId: string;
  title: string;
  wanted?: string;
  snapshot?: object | null;
  failure: string;
  children: ReactNode;
};

/** What every screen of one repository has around its content. */
export function RepoScreen({ repoId, title, wanted, snapshot, failure, children }: Props) {
  const at = { snapshot: wanted };
  return (
    <main className="mx-auto flex max-w-4xl flex-col gap-4 p-4">
      <nav className="flex flex-wrap gap-4">
        <Link href="/" className="underline">
          All repositories
        </Link>
        <Link href={screen(repoId, "", at)} className="underline">
          Report
        </Link>
        <Link href={screen(repoId, "files", at)} className="underline">
          Files
        </Link>
        <Link href={screen(repoId, "symbols", at)} className="underline">
          Symbols
        </Link>
        <Link href={screen(repoId, "analysis", at)} className="underline">
          Analysis
        </Link>
        <Link href={screen(repoId, "snapshots")} className="underline">
          Snapshots
        </Link>
      </nav>
      <h1 className="text-2xl font-bold break-all">{title}</h1>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {snapshot === undefined && !failure && <p>Loading…</p>}
      {snapshot === null && <p>No finished analysis yet. Start one from the list of repositories.</p>}
      {children}
    </main>
  );
}
