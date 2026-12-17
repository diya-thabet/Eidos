import Link from "next/link";

import type { SymbolPage } from "@/lib/api";
import type { GraphNode } from "@/lib/graph-model";
import { screen } from "@/lib/links";
import { plural } from "@/lib/plural";

import { Loading } from "./kit";
import { SymbolLink } from "./symbol-link";
import { card } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

type Props = { repoId: string; wanted?: string; node: GraphNode; connections: number };

/** The functions found in one file, each a way to its code. */
function Functions({ repoId, wanted, path }: { repoId: string; wanted?: string; path: string }) {
  const { at } = useSnapshot(repoId, wanted);
  const query = new URLSearchParams({ file_path: path, limit: "500" });
  const { data } = useLoad<SymbolPage>(at && `${at}/symbols?${query}`);
  if (!data) return <Loading />;
  if (!data.items.length) return <p className="text-sm text-muted">No functions or classes were found in it.</p>;
  return (
    <ul aria-label="In this file" className="flex max-h-72 flex-col gap-1 overflow-y-auto text-sm" tabIndex={0}>
      {data.items.map((symbol) => (
        <li key={symbol.id}>
          <SymbolLink repoId={repoId} wanted={wanted} name={symbol.fq_name} />
        </li>
      ))}
    </ul>
  );
}

function FileDetails({ repoId, wanted, path }: { repoId: string; wanted?: string; path: string }) {
  return (
    <section aria-label="Selected file" className={`${card} flex flex-col gap-2`}>
      <Link href={screen(repoId, "files", { path, snapshot: wanted })} className="font-semibold break-all underline">
        {path}
      </Link>
      <Functions repoId={repoId} wanted={wanted} path={path} />
    </section>
  );
}

export function GraphDetails({ repoId, wanted, node, connections }: Props) {
  const { at } = node;
  if (node.kind === "file") return <FileDetails repoId={repoId} wanted={wanted} path={node.id} />;
  return (
    <section aria-label="Selected symbol" className={card}>
      {at ? <SymbolLink repoId={repoId} wanted={wanted} name={node.id} /> : <strong>{node.id}</strong>}
      <p>{at ? `${node.kind} in ${at.file}, lines ${at.start} to ${at.end}` : node.kind}</p>
      <p>{plural(connections, "connection")}</p>
    </section>
  );
}
