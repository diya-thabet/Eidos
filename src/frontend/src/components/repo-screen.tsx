import Link from "next/link";
import type { ReactNode } from "react";

import { EmptyState, Loading } from "./kit";
import { RepoNav } from "./repo-nav";
import { problem } from "./ui";

type ShellProps = {
  repoId: string;
  title: string;
  wanted?: string;
  failure: string;
  children: ReactNode;
};

/** The side bar, the heading and what went wrong: around every screen of one repository. */
export function RepoShell({ repoId, title, wanted, failure, children }: ShellProps) {
  return (
    <div className="mx-auto grid w-full max-w-7xl gap-4 p-4 lg:grid-cols-[13rem_minmax(0,1fr)] lg:gap-8">
      <aside className="min-w-0 lg:sticky lg:top-20 lg:self-start">
        <RepoNav repoId={repoId} wanted={wanted} />
      </aside>
      <main className="flex min-w-0 flex-col gap-4">
        <h1 className="text-3xl font-bold tracking-tight break-all">{title}</h1>
        {failure && (
          <>
            <p role="alert" className={problem}>
              {failure}
            </p>
            <Link href="/" className="self-start underline">
              Back to your repositories
            </Link>
          </>
        )}
        {children}
      </main>
    </div>
  );
}

type Props = ShellProps & { snapshot?: object | null };

/** A screen that shows one finished analysis, or says why it cannot. */
export function RepoScreen({ snapshot, children, ...shell }: Props) {
  return (
    <RepoShell {...shell}>
      {snapshot === undefined && !shell.failure && <Loading />}
      {snapshot === null && (
        <EmptyState title="No finished analysis yet">Start one from the list of repositories.</EmptyState>
      )}
      {children}
    </RepoShell>
  );
}
