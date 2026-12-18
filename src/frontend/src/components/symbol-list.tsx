"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";

import type { SymbolPage } from "@/lib/api";
import { screen } from "@/lib/links";

import { Badge } from "./kit";
import { MeaningSearch } from "./meaning-search";
import { RepoScreen } from "./repo-screen";
import { card, enter, field, hoverRow, secondary } from "./ui";
import { useLoad } from "./use-load";
import { useSnapshot } from "./use-snapshot";

const PAGE = 50;
const KINDS = ["class", "interface", "method", "constructor", "property", "struct", "enum", "record"];

type Where = { repoId: string; wanted?: string };

const placeIn = (address: { get: (name: string) => string | null }) => ({
  kind: address.get("kind") ?? "",
  offset: Number(address.get("offset")) || 0,
});

/** The kind and page live in the address, so going back from a symbol returns to them. */
function usePlace({ repoId, wanted }: Where) {
  const address = useSearchParams();
  const [place, setPlace] = useState(() => placeIn(address));
  const [seen, setSeen] = useState(address.toString());
  // a link to this same screen changes the address without starting the screen again
  if (seen !== address.toString()) {
    setSeen(address.toString());
    setPlace(placeIn(address));
  }
  const move = (kind: string, offset: number) => {
    setPlace({ kind, offset });
    const query = { snapshot: wanted, kind, offset: offset ? String(offset) : "" };
    window.history.replaceState(null, "", screen(repoId, "symbols", query));
  };
  return { ...place, move };
}

function Symbols({ repoId, wanted, page }: Where & { page: SymbolPage }) {
  return (
    <ul aria-label="Symbols" className={`${card} ${enter} flex flex-col divide-y divide-line py-1`}>
      {page.items.map((symbol) => (
        <li key={symbol.id} className={`${hoverRow} -mx-2 flex flex-col gap-1 px-2 py-3`}>
          <Link
            href={screen(repoId, "symbol", { name: symbol.fq_name, snapshot: wanted })}
            className="font-medium break-all underline"
          >
            {symbol.fq_name}
          </Link>
          <p className="text-sm break-all text-muted">
            <Badge tone="quiet">{symbol.kind}</Badge> {symbol.file_path}:{symbol.start_line}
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
  const { kind, offset, move } = usePlace({ repoId, wanted });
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
      {at && <MeaningSearch repoId={repoId} wanted={wanted} at={at} />}
      <label className="flex max-w-xs flex-col">
        Kind
        <select
          className={field}
          value={kind}
          onChange={(event) => move(event.target.value, 0)}
        >
          <option value="">
            All kinds
          </option>
          {KINDS.map((each) => (
            <option key={each} value={each}>
              {each}
            </option>
          ))}
        </select>
      </label>
      {symbols.data && <Symbols repoId={repoId} wanted={wanted} page={symbols.data} />}
      {symbols.data && <Pager page={symbols.data} onMove={(next) => move(kind, next)} />}
    </RepoScreen>
  );
}
