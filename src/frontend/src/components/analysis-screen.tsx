"use client";

import Link from "next/link";

import { ANALYSES } from "@/lib/analyses";
import { screen } from "@/lib/links";

import { DataTable } from "./data-table";
import { Loading } from "./kit";
import { RepoScreen } from "./repo-screen";
import { useAnalysis } from "./use-analysis";
import { useSnapshot } from "./use-snapshot";

type Props = { repoId: string; view: string; wanted?: string };

export function AnalysisScreen({ repoId, view, wanted }: Props) {
  const analysis = ANALYSES.find((each) => each.view === view) ?? ANALYSES[0];
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const result = useAnalysis(at, analysis);
  const shown = result.summary;

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || result.failure}
      title={analysis.label}
    >
      <ul aria-label="Analyses" className="flex flex-wrap gap-4">
        {ANALYSES.map((each) => (
          <li key={each.view}>
            <Link
              href={screen(repoId, "analysis", { view: each.view, snapshot: wanted })}
              aria-current={each === analysis ? "page" : undefined}
              className={each === analysis ? "font-semibold" : "underline"}
            >
              {each.label}
            </Link>
          </li>
        ))}
      </ul>
      {at && !shown && !result.failure && <Loading label="Working…" />}
      {shown && <p>{shown.sentence}</p>}
      {shown?.tables
        .filter((data) => data.rows.length)
        .map((data) => <DataTable key={data.title} data={data} repoId={repoId} wanted={wanted} />)}
    </RepoScreen>
  );
}
