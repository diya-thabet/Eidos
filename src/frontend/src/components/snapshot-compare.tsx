"use client";

import { useState } from "react";

import { api, type Snapshot, type SnapshotDiff, when } from "@/lib/api";

import { card, field, secondary } from "./ui";

const SHOWN = 100;

type Changes = { label: string; symbols: SnapshotDiff["added"] };

function ChangeList({ label, symbols = [] }: Changes) {
  if (!symbols.length) return null;
  return (
    <div>
      <h3 className="font-semibold">{label}</h3>
      <ul aria-label={label} className="text-sm">
        {symbols.slice(0, SHOWN).map((symbol) => (
          <li key={symbol.fq_name} className="break-all">
            {symbol.kind} {symbol.fq_name} ({symbol.file_path})
          </li>
        ))}
      </ul>
      {symbols.length > SHOWN && <p>and {symbols.length - SHOWN} more</p>}
    </div>
  );
}

function Difference({ diff }: { diff: SnapshotDiff }) {
  const { added = [], removed = [], modified = [] } = diff;
  return (
    <div className="flex flex-col gap-2">
      <p>
        {added.length} added, {removed.length} removed, {modified.length} changed
      </p>
      <ChangeList label="Added" symbols={added} />
      <ChangeList label="Removed" symbols={removed} />
      <ChangeList label="Changed" symbols={modified} />
    </div>
  );
}

type ChoiceProps = { label: string; value: string; snapshots: Snapshot[]; onChange: (id: string) => void };

function Choice({ label, value, snapshots, onChange }: ChoiceProps) {
  return (
    <label className="flex flex-col">
      {label}
      <select className={field} value={value} onChange={(event) => onChange(event.target.value)}>
        {snapshots.map((snapshot) => (
          <option key={snapshot.id} value={snapshot.id} className="text-black">
            {when(snapshot.created_at)} ({snapshot.id})
          </option>
        ))}
      </select>
    </label>
  );
}

type Props = { repo: string; finished: Snapshot[]; onFailure: (error: unknown) => void };

/** What changed between two finished snapshots; starts with the two newest. */
export function SnapshotCompare({ repo, finished, onFailure }: Props) {
  const [chosenFrom, setFrom] = useState("");
  const [chosenTo, setTo] = useState("");
  const [diff, setDiff] = useState<SnapshotDiff>();
  const from = chosenFrom || finished[1].id;
  const to = chosenTo || finished[0].id;

  function compare() {
    setDiff(undefined);
    // older first: the API reads this address as "from the first to the second"
    const path = `${repo}/snapshots/${encodeURIComponent(from)}/diff/${encodeURIComponent(to)}`;
    api<SnapshotDiff>(path).then(setDiff, onFailure);
  }

  return (
    <section aria-labelledby="compare" className={`${card} flex flex-col gap-3`}>
      <h2 id="compare" className="text-xl font-semibold">
        Compare
      </h2>
      <div className="flex flex-wrap items-end gap-3">
        <Choice label="From" value={from} snapshots={finished} onChange={setFrom} />
        <Choice label="To" value={to} snapshots={finished} onChange={setTo} />
        <button className={secondary} onClick={compare}>
          Compare
        </button>
      </div>
      {diff && <Difference diff={diff} />}
    </section>
  );
}
