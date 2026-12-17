"use client";

import { useCallback, useEffect, useState } from "react";

import { api, type Document } from "@/lib/api";

import { EmptyState, Loading } from "./kit";
import { RepoScreen } from "./repo-screen";
import { card, enter, field, primary, problem } from "./ui";
import { useFailure } from "./use-failure";
import { useSnapshot } from "./use-snapshot";

/** The documents of one snapshot, and making them. */
function useDocuments(at: string | undefined) {
  const [documents, setDocuments] = useState<Document[]>();
  const [busy, setBusy] = useState(false);
  const { failure, fail } = useFailure();
  const load = useCallback(() => api<Document[]>(`${at}/docs`).then(setDocuments, fail), [at, fail]);

  useEffect(() => {
    if (at) void load();
  }, [at, load]);

  async function generate() {
    setBusy(true);
    await api(`${at}/docs`, "POST").then(load, fail);
    setBusy(false);
  }

  return { documents, busy, failure, generate };
}

/** A document is written from the analysed code, so its source is shown, not turned into a page. */
function Text({ document }: { document: Document }) {
  return (
    <div
      role="region"
      aria-label={document.title}
      tabIndex={0}
      className={`${card} ${enter} overflow-x-auto text-sm leading-relaxed whitespace-pre-wrap`}
    >
      {document.markdown}
    </div>
  );
}

type PickerProps = { documents: Document[]; chosen?: number; onChoose: (id: number) => void };

/** A repository has a document per module, so they are picked from a list that stays small. */
function Picker({ documents, chosen, onChoose }: PickerProps) {
  return (
    <label className="flex max-w-xl flex-col">
      Document
      <select className={field} value={chosen ?? ""} onChange={(event) => onChoose(Number(event.target.value))}>
        <option value="" disabled className="text-black">
          Choose one of {documents.length}
        </option>
        {documents.map((document) => (
          <option key={String(document.id)} value={String(document.id)} className="text-black">
            {document.title}
          </option>
        ))}
      </select>
    </label>
  );
}

export function DocsScreen({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const { documents, busy, failure: docsFailure, generate } = useDocuments(at);
  const [chosen, setChosen] = useState<number>();
  const open = documents?.find((document) => document.id === chosen);

  return (
    <RepoScreen repoId={repoId} wanted={wanted} snapshot={snapshot} failure={failure} title="Documents">
      {docsFailure && (
        <p role="alert" className={problem}>
          {docsFailure}
        </p>
      )}
      <div>
        <button className={primary} disabled={!at || busy} onClick={generate}>
          {busy ? "Generating…" : "Generate documents"}
        </button>
      </div>
      {busy && <Loading label="Writing the documents…" />}
      {documents?.length === 0 && !busy && (
        <EmptyState title="No documents yet">Generate them from the analysed code.</EmptyState>
      )}
      {documents && documents.length > 0 && <Picker documents={documents} chosen={chosen} onChoose={setChosen} />}
      {open && <Text document={open} />}
    </RepoScreen>
  );
}
