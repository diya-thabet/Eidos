"use client";

import Link from "next/link";

import type { Callers, SymbolDetail } from "@/lib/api";
import { screen } from "@/lib/links";

import { RepoScreen } from "./repo-screen";
import { SourceCode } from "./source-code";
import { card, hoverRow } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

type Where = { repoId: string; wanted?: string };

function CalledBy({ repoId, wanted, callers }: Where & { callers: Callers }) {
  return (
    <section aria-labelledby="callers" className="flex flex-col gap-2">
      <h2 id="callers" className="text-xl font-semibold">
        Called by
      </h2>
      {!callers.callers.length && <p>Nothing calls it.</p>}
      <ul aria-label="Callers" className={`${card} flex flex-col divide-y divide-line py-1`}>
        {callers.callers.map((caller) => (
          <li key={caller.fq_name} className={`${hoverRow} -mx-2 px-2 py-2`}>
            <Link
              href={screen(repoId, "symbol", { name: caller.fq_name, snapshot: wanted })}
              className="break-all underline"
            >
              {caller.fq_name}
            </Link>
            <span className="text-sm break-all text-muted">
              {" "}
              {caller.file_path}:{caller.start_line}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** One symbol: where it is, its code, and who calls it. */
export function SymbolView({ repoId, name, wanted }: Where & { name: string }) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const path = at && `${at}/symbols/${encodeURIComponent(name)}`;
  const symbol = useLoad<SymbolDetail>(path);
  const callers = useLoad<Callers>(path && `${path}/callers`);
  const found = symbol.data;

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || symbol.failure}
      title={name}
    >
      {found && (
        <>
          <p className="break-all">
            {found.kind} in{" "}
            <Link href={screen(repoId, "files", { path: found.file_path, snapshot: wanted })} className="underline">
              {found.file_path}
            </Link>
            , lines {found.start_line} to {found.end_line}
          </p>
          <SourceCode name={found.fq_name} code={found.source_code ?? ""} />
        </>
      )}
      {callers.data && <CalledBy repoId={repoId} wanted={wanted} callers={callers.data} />}
    </RepoScreen>
  );
}
