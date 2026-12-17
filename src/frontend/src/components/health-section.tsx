import type { Finding, HealthReport, HealthScore } from "@/lib/api";

import { Badge, Loading } from "./kit";
import { card, cell, enter, hoverRow } from "./ui";

const SHOWN = 50;

const SEVERITY = new Map<string, "bad" | "busy">([
  ["critical", "bad"],
  ["error", "bad"],
  ["warning", "busy"],
]);

const readable = (category: string) => category.replaceAll("_", " ");

/** 75 and above is good, 50 and above needs care. */
const toneOf = (value: number) => (value >= 75 ? "text-green-600" : value >= 50 ? "text-amber-500" : "text-red-600");

function Ring({ value }: { value: number }) {
  return (
    <svg viewBox="0 0 36 36" aria-hidden="true" className={`size-36 -rotate-90 fill-none ${toneOf(value)}`}>
      <circle cx="18" cy="18" r="15.9155" strokeWidth="3" className="stroke-ink/10" />
      {/* the circle is 100 long, so the dash is the score itself */}
      <circle
        cx="18"
        cy="18"
        r="15.9155"
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray={`${value} 100`}
        className="stroke-current motion-safe:transition-[stroke-dasharray] motion-safe:duration-1000 motion-safe:ease-out motion-safe:starting:[stroke-dasharray:0_100]"
      />
    </svg>
  );
}

function Bar({ name, value }: { name: string; value: number }) {
  return (
    <li className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 text-sm">
      <span className="capitalize">{name}</span>
      <span className="font-semibold tabular-nums">{value}</span>
      <span className={`col-span-2 h-1.5 overflow-hidden rounded-full bg-ink/10 ${toneOf(value)}`}>
        <span
          className="block h-full rounded-full bg-current motion-safe:transition-[width] motion-safe:duration-700 motion-safe:starting:!w-0"
          style={{ width: `${value}%` }}
        />
      </span>
    </li>
  );
}

function Score({ score }: { score: HealthScore }) {
  return (
    <div className={`${card} ${enter} grid items-center gap-6 sm:grid-cols-[auto_1fr]`}>
      <div className="relative mx-auto grid place-items-center">
        <Ring value={score.overall} />
        <div className="absolute text-center">
          <p className="text-3xl font-bold tabular-nums">{score.overall}</p>
          <p className="text-sm text-muted">Grade {score.grade}</p>
        </div>
      </div>
      <ul aria-label="Scores by category" className="grid gap-x-8 gap-y-3 md:grid-cols-2">
        {score.categories.map((part) => (
          <Bar key={part.category} name={readable(part.category)} value={part.score} />
        ))}
      </ul>
    </div>
  );
}

function Categories({ findings }: { findings: Finding[] }) {
  const counts = new Map<string, number>();
  for (const finding of findings) counts.set(finding.category, (counts.get(finding.category) ?? 0) + 1);
  return (
    <div className={`${card} overflow-x-auto`}>
      <table aria-label="Findings by category" className="w-full">
        <thead>
          <tr>
            <th className={cell}>Category</th>
            <th className={cell}>Findings</th>
          </tr>
        </thead>
        <tbody>
          {[...counts]
            .sort((a, b) => b[1] - a[1])
            .map(([category, count]) => (
              <tr key={category} className={hoverRow}>
                <td className={cell}>{readable(category)}</td>
                <td className={`${cell} tabular-nums`}>{count}</td>
              </tr>
            ))}
        </tbody>
      </table>
    </div>
  );
}

/** Messages and paths come from the analysed code: they are only ever shown as text. */
function Findings({ findings }: { findings: Finding[] }) {
  const more = findings.length - SHOWN;
  return (
    <>
      <ul aria-label="Findings" className="flex flex-col gap-2">
        {findings.slice(0, SHOWN).map((finding, position) => (
          <li key={position} className={`${card} flex flex-col gap-2 py-3`}>
            <p className="break-words">{finding.message}</p>
            <p className="text-sm break-all text-muted">
              <Badge tone={SEVERITY.get(finding.severity) ?? "quiet"}>{finding.severity}</Badge> · {finding.rule_id}
              {finding.file && ` · ${finding.file}:${finding.line}`}
            </p>
          </li>
        ))}
      </ul>
      {more > 0 && <p>and {more} more</p>}
    </>
  );
}

function Report({ report }: { report: HealthReport }) {
  const { error = 0, warning = 0, info = 0 } = report.summary;
  return (
    <>
      <p>
        {error} errors, {warning} warnings, {info} notes
      </p>
      <Categories findings={report.findings} />
      <Findings findings={report.findings} />
    </>
  );
}

type Props = { score?: HealthScore; report?: HealthReport; waiting: boolean };

export function HealthSection({ score, report, waiting }: Props) {
  return (
    <section aria-labelledby="health" className="flex flex-col gap-3">
      <h2 id="health" className="text-xl font-semibold">
        Code health
      </h2>
      {score && <Score score={score} />}
      {report && <Report report={report} />}
      {!report && waiting && <Loading label="Running the health rules…" />}
    </section>
  );
}
