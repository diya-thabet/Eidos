"use client";

import { type FormEvent, useState } from "react";

import { type Answer, api } from "@/lib/api";

import { Loading } from "./kit";
import { Markdown } from "./markdown";
import { RepoScreen } from "./repo-screen";
import { SymbolLink } from "./symbol-link";
import { card, enter, field, primary, problem } from "./ui";
import { useAction } from "./use-action";
import { useSnapshot } from "./use-snapshot";

type Where = { repoId: string; wanted?: string };

/** The answer quotes the analysed code: all of it is shown as text. */
function Reply({ repoId, wanted, answer }: Where & { answer: Answer }) {
  return (
    <section aria-label="Answer" className={`${enter} flex flex-col gap-3`}>
      <div className={`${card} flex flex-col gap-3 border-l-4 border-l-accent`}>
        <Markdown text={answer.answer_text} />
        <p className="text-sm text-muted">Confidence: {answer.confidence}</p>
      </div>
      {answer.evidence.length > 0 && (
        <ul aria-label="Evidence" className="grid gap-2 md:grid-cols-2">
          {answer.evidence.map((each, position) => (
            <li key={position} className={`${card} py-3 break-all`}>
              {each.symbol_fq_name && <SymbolLink repoId={repoId} wanted={wanted} name={each.symbol_fq_name} />}{" "}
              <span className="text-sm text-muted">
                {each.file_path}:{each.start_line}
              </span>
            </li>
          ))}
        </ul>
      )}
      {answer.verification.length > 0 && (
        <ul aria-label="How to check it" className={`${card} flex flex-col gap-1`}>
          {answer.verification.map((each, position) => (
            <li key={position} className="break-words">
              {each.description} {each.how_to_verify}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function AskScreen({ repoId, wanted }: Where) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const [question, setQuestion] = useState("");
  const answer = useAction<Answer>();

  function ask(event: FormEvent) {
    event.preventDefault();
    if (question.trim()) void answer.run(() => api<Answer>(`${at}/ask`, "POST", { question }));
  }

  return (
    <RepoScreen repoId={repoId} wanted={wanted} snapshot={snapshot} failure={failure} title="Ask about the code">
      <form onSubmit={ask} className={`${card} flex flex-col items-start gap-3`}>
        <label className="flex w-full flex-col">
          Question
          <input className={field} placeholder="Who calls create_app?" value={question} onChange={(event) => setQuestion(event.target.value)} />
        </label>
        <button className={primary} disabled={!at || answer.busy}>
          Ask
        </button>
      </form>
      {answer.busy && <Loading label="Looking…" />}
      {answer.failure && (
        <p role="alert" className={problem}>
          {answer.failure}
        </p>
      )}
      {answer.result && <Reply repoId={repoId} wanted={wanted} answer={answer.result} />}
    </RepoScreen>
  );
}
