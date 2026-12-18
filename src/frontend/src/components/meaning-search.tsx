"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";

import { api, type MeaningResults } from "@/lib/api";
import { screen } from "@/lib/links";

import { Badge } from "./kit";
import { card, enter, field, primary, problem } from "./ui";
import { useFailure } from "./use-failure";

type Props = { repoId: string; wanted?: string; at: string };

function Notice({ found }: { found: MeaningResults }) {
  if (found.state === "unavailable") {
    return <p role="status">Search by meaning is not switched on for this server.</p>;
  }
  if (found.state === "preparing") {
    return (
      <p role="status">
        Getting ready: {found.done} of {found.total} symbols are done. Press Find again in a few minutes.
      </p>
    );
  }
  return found.hits.length ? null : <p role="status">Nothing close to that was found.</p>;
}

function Closest({ repoId, wanted, found }: Omit<Props, "at"> & { found: MeaningResults }) {
  if (found.state !== "ready" || !found.hits.length) return null;
  return (
    <ul aria-label="Closest symbols" className={`${card} ${enter} flex flex-col divide-y divide-line py-1`}>
      {found.hits.map((hit) => (
        <li key={hit.entity_id} className="flex flex-col gap-1 py-3">
          <Link
            href={screen(repoId, "symbol", { name: hit.entity_id, snapshot: wanted })}
            className="font-medium break-all underline"
          >
            {hit.entity_id}
          </Link>
          <p className="text-sm break-all text-muted">
            <Badge tone="quiet">{String(hit.metadata?.kind ?? "")}</Badge> {hit.file_path}:
            {String(hit.metadata?.start_line ?? "")}
          </p>
        </li>
      ))}
    </ul>
  );
}

/** Find symbols by what they do, not by their names. The answer says when it cannot give one yet. */
export function MeaningSearch({ repoId, wanted, at }: Props) {
  const [question, setQuestion] = useState("");
  const [found, setFound] = useState<MeaningResults>();
  const [busy, setBusy] = useState(false);
  const { failure, fail, clear } = useFailure();

  async function ask(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) return;
    clear();
    setBusy(true);
    try {
      setFound(await api<MeaningResults>(`${at}/search/meaning?${new URLSearchParams({ q: question.trim(), limit: "20" })}`));
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex flex-col gap-3">
      <form role="search" onSubmit={ask} className="flex max-w-2xl items-end gap-2">
        <label className="flex flex-1 flex-col">
          Find by meaning
          <input
            className={field}
            value={question}
            placeholder="where are passwords checked?"
            onChange={(event) => setQuestion(event.target.value)}
          />
        </label>
        <button type="submit" className={primary} disabled={busy}>
          Find
        </button>
      </form>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {found && <Notice found={found} />}
      {found && <Closest repoId={repoId} wanted={wanted} found={found} />}
    </section>
  );
}
