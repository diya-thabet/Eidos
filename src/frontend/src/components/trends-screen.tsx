"use client";

import { when } from "@/lib/api";

import { Loading } from "./kit";
import { RepoScreen } from "./repo-screen";
import { card, cell, enter, hoverRow } from "./ui";
import { useSnapshot } from "./use-snapshot";
import { MEASURES, type Point, useTrend } from "./use-trend";

const WIDTH = 120;
const HEIGHT = 32;

/** The line of one measure, drawn between its own lowest and highest value. */
function Sparkline({ label, values }: { label: string; values: number[] }) {
  const low = Math.min(...values);
  const range = Math.max(...values) - low || 1;
  const points = values.map((value, i) => {
    const x = (i / (values.length - 1)) * WIDTH;
    return `${x},${HEIGHT - 2 - ((value - low) / range) * (HEIGHT - 4)}`;
  });
  const summary = `${label}: ${values[0]} to ${values.at(-1)}`;

  return (
    <figure className={`${card} ${enter} flex flex-col gap-2`}>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={summary} className="w-full text-accent">
        {/* the line draws itself: it counts as 1 long, so one dash covers it */}
        <polyline
          points={points.join(" ")}
          pathLength={1}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          className="[stroke-dasharray:1] motion-safe:transition-[stroke-dashoffset] motion-safe:duration-1000 motion-safe:starting:[stroke-dashoffset:1]"
        />
      </svg>
      <figcaption className="text-sm">{summary}</figcaption>
    </figure>
  );
}

function History({ points }: { points: Point[] }) {
  return (
    <div className={`${card} overflow-x-auto`} role="region" aria-label="History" tabIndex={0}>
      <table aria-label="Analyses over time" className="w-full">
        <thead>
          <tr>
            {["Analysed", ...MEASURES].map((head) => (
              <th key={head} className={cell}>
                {head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {points.map((point) => (
            <tr key={point.id} className={hoverRow}>
              <td className={cell}>{when(point.at)}</td>
              {MEASURES.map((measure, i) => (
                <td key={measure} className={cell}>
                  {point.values.at(i)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** One analysis has numbers but no line to draw. */
function Trend({ points }: { points: Point[] }) {
  if (points.length === 0) return null;
  return (
    <>
      {points.length === 1 ? (
        <p>Analyse the repository again to see how these change.</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {MEASURES.map((measure, i) => (
            <Sparkline key={measure} label={measure} values={points.map((point) => point.values.at(i) ?? 0)} />
          ))}
        </div>
      )}
      <History points={points} />
    </>
  );
}

export function TrendsScreen({ repoId }: { repoId: string }) {
  const { snapshot, failure } = useSnapshot(repoId, undefined);
  const { points, failure: trendFailure } = useTrend(repoId);

  return (
    <RepoScreen repoId={repoId} snapshot={snapshot} failure={failure || trendFailure} title="Trends">
      {!points && !trendFailure && <Loading label="Working…" />}
      {points && <Trend points={points} />}
    </RepoScreen>
  );
}
