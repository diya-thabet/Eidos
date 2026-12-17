import Link from "next/link";
import type { ReactNode } from "react";

import { screen } from "@/lib/links";

import { EmptyState, Loading } from "./kit";
import { problem } from "./ui";

const SCREENS = [
  ["", "Report"],
  ["files", "Files"],
  ["symbols", "Symbols"],
  ["analysis", "Analysis"],
  ["graph", "Graph"],
  ["risk", "Risk"],
  ["trends", "Trends"],
  ["ask", "Ask"],
  ["review", "Review"],
  ["docs", "Documents"],
  ["snapshots", "Snapshots"],
] as const;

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
        {SCREENS.map(([name, label]) => (
          <Link key={label} href={screen(repoId, name, name === "snapshots" ? {} : at)} className="underline">
            {label}
          </Link>
        ))}
      </nav>
      <h1 className="text-2xl font-bold break-all">{title}</h1>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {snapshot === undefined && !failure && <Loading />}
      {snapshot === null && <EmptyState title="No finished analysis yet">Start one from the list of repositories.</EmptyState>}
      {children}
    </main>
  );
}
