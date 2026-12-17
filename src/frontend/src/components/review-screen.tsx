"use client";

import { type FormEvent, useState } from "react";

import { api, type Review } from "@/lib/api";

import { Badge, Loading } from "./kit";
import { Markdown } from "./markdown";
import { RepoScreen } from "./repo-screen";
import { SymbolLink } from "./symbol-link";
import { card, enter, field, primary, problem, SEVERITY } from "./ui";
import { useAction } from "./use-action";
import { useSnapshot } from "./use-snapshot";

type Where = { repoId: string; wanted?: string };

function Findings({ findings }: { findings: Review["findings"] }) {
  return (
    <ul aria-label="Findings" className="flex flex-col gap-2">
      {findings.map((finding, position) => (
        <li key={position} className={`${card} flex flex-col gap-1`}>
          <p className="font-semibold break-words">{finding.title}</p>
          <p className="break-words">{finding.description}</p>
          <p className="text-sm break-all text-muted">
            <Badge tone={SEVERITY.get(finding.severity) ?? "quiet"}>{finding.severity}</Badge> · {finding.file_path}:{finding.line}
          </p>
        </li>
      ))}
    </ul>
  );
}

function Verdict({ repoId, wanted, review }: Where & { review: Review }) {
  return (
    <section aria-label="Review result" className={`${enter} flex flex-col gap-3`}>
      <p className={`${card} text-lg font-semibold`}>
        Risk {review.risk_score} of 100 ({review.risk_level}), {review.files_changed.length} files changed
      </p>
      {review.llm_summary && <Markdown text={review.llm_summary} />}
      <Findings findings={review.findings} />
      <h2 className="text-xl font-semibold">Also affected</h2>
      <ul aria-label="Also affected" className={`${card} flex flex-col gap-1`}>
        {review.impacted_symbols.map((each) => (
          <li key={each.fq_name}>
            <SymbolLink repoId={repoId} wanted={wanted} name={each.fq_name} />
          </li>
        ))}
      </ul>
    </section>
  );
}

export function ReviewScreen({ repoId, wanted }: Where) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const [diff, setDiff] = useState("");
  const review = useAction<Review>();

  function send(event: FormEvent) {
    event.preventDefault();
    if (diff.trim()) void review.run(() => api<Review>(`${at}/review`, "POST", { diff }));
  }

  return (
    <RepoScreen repoId={repoId} wanted={wanted} snapshot={snapshot} failure={failure} title="Review a change">
      <form onSubmit={send} className={`${card} flex flex-col items-start gap-3`}>
        <label className="flex w-full flex-col">
          Unified diff
          <textarea
            className={`${field} h-48 font-mono text-sm`}
            placeholder="Paste the output of git diff"
            value={diff}
            onChange={(event) => setDiff(event.target.value)}
          />
        </label>
        <button className={primary} disabled={!at || review.busy}>
          Review
        </button>
      </form>
      {review.busy && <Loading label="Reviewing…" />}
      {review.failure && (
        <p role="alert" className={problem}>
          {review.failure}
        </p>
      )}
      {review.result && <Verdict repoId={repoId} wanted={wanted} review={review.result} />}
    </RepoScreen>
  );
}
