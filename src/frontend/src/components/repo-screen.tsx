import type { ReactNode } from "react";

import { EmptyState, Loading } from "./kit";
import { RepoNav } from "./repo-nav";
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
  return (
    <div className="mx-auto grid w-full max-w-7xl gap-4 p-4 lg:grid-cols-[13rem_minmax(0,1fr)] lg:gap-8">
      <aside className="min-w-0 lg:sticky lg:top-20 lg:self-start">
        <RepoNav repoId={repoId} wanted={wanted} />
      </aside>
      <main className="flex min-w-0 flex-col gap-4">
        <h1 className="text-3xl font-bold tracking-tight break-all">{title}</h1>
        {failure && (
          <p role="alert" className={problem}>
            {failure}
          </p>
        )}
        {snapshot === undefined && !failure && <Loading />}
        {snapshot === null && (
          <EmptyState title="No finished analysis yet">Start one from the list of repositories.</EmptyState>
        )}
        {children}
      </main>
    </div>
  );
}
