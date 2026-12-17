"use client";

import Link from "next/link";
import { useState } from "react";

import type { SymbolPage } from "@/lib/api";
import { screen } from "@/lib/links";

import { RepoScreen } from "./repo-screen";
import { field, secondary } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

const PAGE = 50;
const KINDS = ["class", "interface", "method", "constructor", "property", "struct", "enum", "record"];

type Where = { repoId: string; wanted?: string };

function Symbols({ repoId, wanted, page }: Where & { page: SymbolPage }) {
  return (
    <ul aria-label="Symbols" className="flex flex-col gap-2">
      {page.items.map((symbol) => (
        <li key={symbol.id}>
          <Link
            href={screen(repoId, "symbol", { name: symbol.fq_name, snapshot: wanted })}
            className="break-all underline"
          >
            {symbol.fq_name}
          </Link>
          <p className="text-sm break-all opacity-80">
            {symbol.kind} · {symbol.file_path}:{symbol.start_line}
          </p>
        </li>
      ))}
    </ul>
  );
}

type PagerProps = { page: SymbolPage; onMove: (offset: number) => void };

function Pager({ page, onMove }: PagerProps) {
  const last = page.offset + page.items.length;
  return (
    <div className="flex items-center gap-3">
      <button className={secondary} disabled={page.offset === 0} onClick={() => onMove(page.offset - PAGE)}>
        Previous
      </button>
      <button className={secondary} disabled={!page.has_more} onClick={() => onMove(page.offset + PAGE)}>
        Next
      </button>
      <p>
        {page.items.length ? page.offset + 1 : 0} to {last} of {page.total}
      </p>
    </div>
  );
}

export function SymbolList({ repoId, wanted }: Where) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const [kind, setKind] = useState("");
  const [offset, setOffset] = useState(0);
  const query = new URLSearchParams({ limit: String(PAGE), offset: String(offset), ...(kind && { kind }) });
  const symbols = useLoad<SymbolPage>(at && `${at}/symbols?${query}`);

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || symbols.failure}
      title="Symbols"
    >
      <label className="flex max-w-xs flex-col">
        Kind
        <select
          className={field}
          value={kind}
          onChange={(event) => {
            setKind(event.target.value);
            setOffset(0);
          }}
        >
          <option value="" className="text-black">
            All kinds
          </option>
          {KINDS.map((each) => (
            <option key={each} value={each} className="text-black">
              {each}
            </option>
          ))}
        </select>
      </label>
      {symbols.data && <Symbols repoId={repoId} wanted={wanted} page={symbols.data} />}
      {symbols.data && <Pager page={symbols.data} onMove={setOffset} />}
    </RepoScreen>
  );
}
