"use client";

import { HOTSPOTS } from "@/lib/hotspot-page";
import { type Level, type Risk, risks } from "@/lib/risk";

import { Loading } from "./kit";
import { RepoScreen } from "./repo-screen";
import { RiskRadar } from "./risk-radar";
import { card, enter } from "./ui";
import { useAnalysis } from "./use-analysis";
import { useSnapshot } from "./use-snapshot";

// outside the component: a new object on every render would ask again on every render
const RISK = {
  view: "risk",
  paths: [HOTSPOTS, "dead-code", "coupling", "clones", "call-cycles"],
  describe: risks,
};

const TONES = new Map<Level, string>([
  ["ok", "bg-green-600"],
  ["warn", "bg-amber-500"],
  ["bad", "bg-red-600"],
]);

function Measure({ risk }: { risk: Risk }) {
  return (
    <li className="flex flex-col gap-1">
      <p>
        <strong>{risk.label}</strong>: {risk.value} of 100 ({risk.level}), {risk.detail}
      </p>
      <span className="h-2 overflow-hidden rounded-full bg-ink/10">
        <span
          className={`${TONES.get(risk.level)} block h-full rounded-full motion-safe:transition-[width] motion-safe:duration-700 motion-safe:starting:!w-0`}
          style={{ width: `${risk.value}%` }}
        />
      </span>
    </li>
  );
}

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
          <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1fr)_24rem]">
            <ul aria-label="Risk measures" className={`${card} ${enter} flex flex-col gap-4`}>
              {shown.map((risk) => (
                <Measure key={risk.label} risk={risk} />
              ))}
            </ul>
            <div className={`${card} ${enter} text-accent`}>
              <RiskRadar risks={shown} />
            </div>
          </div>
        </>
      )}
    </RepoScreen>
  );
}
