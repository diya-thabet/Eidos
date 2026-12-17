"use client";

import Link from "next/link";

import type { SourceFile, SymbolPage } from "@/lib/api";
import { screen } from "@/lib/links";

import { Loading } from "./kit";
import { type Entry, entriesIn } from "./file-entries";
import { RepoScreen } from "./repo-screen";
import { SourceCode } from "./source-code";
import { problem } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

type Where = { repoId: string; wanted?: string };

function Entries({ repoId, wanted, entries }: Where & { entries: Entry[] }) {
  return (
    <ul aria-label="Entries" className="flex flex-col gap-1">
      {entries.map((entry) => (
        <li key={`${entry.path}${entry.folder}`}>
          <Link
            href={screen(repoId, "files", { path: entry.path, snapshot: wanted })}
            className="break-all underline"
          >
            {entry.name}
            {entry.folder && "/"}
          </Link>
        </li>
      ))}
    </ul>
  );
}

function FileCode({ repoId, wanted, at, path }: Where & { at: string; path: string }) {
  const query = new URLSearchParams({ file_path: path, limit: "500" });
  const { data, failure } = useLoad<SymbolPage>(`${at}/symbols?${query}`);
  if (failure) return <p className={problem}>{failure}</p>;
  if (!data) return <Loading />;
  const withCode = data.items.filter((symbol) => symbol.source_code);
  if (!withCode.length) return <p>No symbols were found in this file, so there is no code to show.</p>;
  return (
    <>
      {withCode.map((symbol) => (
        <section key={symbol.id} className="flex flex-col gap-1">
          <h2 className="font-semibold break-all">
            <Link href={screen(repoId, "symbol", { name: symbol.fq_name, snapshot: wanted })} className="underline">
              {symbol.fq_name}
            </Link>
          </h2>
          <p className="text-sm opacity-80">
            {symbol.kind}, lines {symbol.start_line} to {symbol.end_line}
          </p>
          <SourceCode name={symbol.fq_name} code={symbol.source_code ?? ""} />
        </section>
      ))}
    </>
  );
}

/** A file's code, or what a folder holds. */
function Contents({ repoId, wanted, at, path, paths }: Where & { at: string; path: string; paths: string[] }) {
  if (paths.includes(path)) return <FileCode repoId={repoId} wanted={wanted} at={at} path={path} />;
  return <Entries repoId={repoId} wanted={wanted} entries={entriesIn(paths, path)} />;
}

/** Folders and files of a snapshot; a file shows the code of what was found in it. */
export function FileBrowser({ repoId, path, wanted }: Where & { path: string }) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const files = useLoad<SourceFile[]>(at && `${at}/files`);
  const paths = files.data?.map((file) => file.path);
  const up = path.split("/").slice(0, -1).join("/");

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || files.failure}
      title={path || "Files"}
    >
      {path && (
        <Link href={screen(repoId, "files", { path: up, snapshot: wanted })} className="underline">
          Up one folder
        </Link>
      )}
      {at && paths && <Contents repoId={repoId} wanted={wanted} at={at} path={path} paths={paths} />}
    </RepoScreen>
  );
}
