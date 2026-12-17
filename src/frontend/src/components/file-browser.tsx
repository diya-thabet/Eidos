"use client";

import Link from "next/link";

import type { SourceFile, SymbolPage } from "@/lib/api";
import { screen } from "@/lib/links";

import { Icon } from "./icons";
import { Loading } from "./kit";
import { type Entry, entriesIn } from "./file-entries";
import { RepoScreen } from "./repo-screen";
import { SourceCode } from "./source-code";
import { card, enter, hoverRow, problem } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

type Where = { repoId: string; wanted?: string };

function Entries({ repoId, wanted, entries }: Where & { entries: Entry[] }) {
  return (
    <ul aria-label="Entries" className={`${card} ${enter} flex flex-col divide-y divide-line py-1`}>
      {entries.map((entry) => (
        <li key={`${entry.path}${entry.folder}`} className={`${hoverRow} -mx-2 flex items-center gap-3 px-2 py-2`}>
          <span className={entry.folder ? "text-accent" : "text-muted"}>
            <Icon name={entry.folder ? "folder" : "files"} />
          </span>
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

/** Every folder above the one shown, each a way back to it. */
function Crumbs({ repoId, wanted, path }: Where & { path: string }) {
  const parts = path.split("/");
  const at = (depth: number) => screen(repoId, "files", { path: parts.slice(0, depth).join("/"), snapshot: wanted });
  return (
    <nav aria-label="Folders" className="flex flex-wrap items-center gap-2 text-sm">
      <Link href={at(0)} className="underline">
        All files
      </Link>
      {parts.map((part, depth) => (
        <span key={depth} className="flex items-center gap-2 break-all">
          <span aria-hidden="true" className="text-muted">
            /
          </span>
          {depth === parts.length - 1 ? (
            <span aria-current="page">{part}</span>
          ) : (
            <Link href={at(depth + 1)} className="underline">
              {part}
            </Link>
          )}
        </span>
      ))}
    </nav>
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
          <p className="text-sm text-muted">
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

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || files.failure}
      title={path || "Files"}
    >
      {path && <Crumbs repoId={repoId} wanted={wanted} path={path} />}
      {at && paths && <Contents repoId={repoId} wanted={wanted} at={at} path={path} paths={paths} />}
    </RepoScreen>
  );
}
