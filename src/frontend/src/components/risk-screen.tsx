"use client";

import { HOTSPOTS } from "@/lib/hotspot-page";
import { risks } from "@/lib/risk";

import { Loading } from "./kit";
import { RepoScreen } from "./repo-screen";
import { RiskRadar } from "./risk-radar";
import { card } from "./ui";
import { useAnalysis } from "./use-analysis";
import { useSnapshot } from "./use-snapshot";

// outside the component: a new object on every render would ask again on every render
const RISK = {
  view: "risk",
  paths: [HOTSPOTS, "dead-code", "coupling", "clones", "call-cycles"],
  describe: risks,
};

export function RiskScreen({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const { snapshot, at, failure } = useSnapshot(repoId, wanted);
  const result = useAnalysis(at, RISK);
  const shown = result.summary;

  return (
    <RepoScreen
      repoId={repoId}
      wanted={wanted}
      snapshot={snapshot}
      failure={failure || result.failure}
      title="Risk"
    >
      {at && !shown && !result.failure && <Loading label="Working…" />}
      {shown && (
        <>
          <RiskRadar risks={shown} />
          <ul aria-label="Risk measures" className={`${card} flex flex-col gap-1`}>
            {shown.map((risk) => (
              <li key={risk.label}>
                <strong>{risk.label}</strong>: {risk.value} of 100 ({risk.level}), {risk.detail}
              </li>
            ))}
          </ul>
        </>
      )}
    </RepoScreen>
  );
}
