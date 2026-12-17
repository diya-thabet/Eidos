import type { Finding, HealthReport, HealthScore } from "@/lib/api";

import { Loading } from "./kit";
import { card, cell } from "./ui";

const SHOWN = 50;

const readable = (category: string) => category.replaceAll("_", " ");

function Score({ score }: { score: HealthScore }) {
  return (
    <div className={card}>
      <p className="text-4xl font-bold">{score.overall}</p>
      <p>Grade {score.grade}</p>
      <ul className="text-sm opacity-80">
        {score.categories.map((part) => (
          <li key={part.category}>
            {readable(part.category)}: {part.score}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Categories({ findings }: { findings: Finding[] }) {
  const counts = new Map<string, number>();
  for (const finding of findings) counts.set(finding.category, (counts.get(finding.category) ?? 0) + 1);
  return (
    <table aria-label="Findings by category">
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
            <tr key={category}>
              <td className={cell}>{readable(category)}</td>
              <td className={cell}>{count}</td>
            </tr>
          ))}
      </tbody>
    </table>
  );
}

/** Messages and paths come from the analysed code: they are only ever shown as text. */
function Findings({ findings }: { findings: Finding[] }) {
  const more = findings.length - SHOWN;
  return (
    <>
      <ul aria-label="Findings" className="flex flex-col gap-2">
        {findings.slice(0, SHOWN).map((finding, position) => (
          <li key={position} className={card}>
            <p className="break-words">{finding.message}</p>
            <p className="text-sm break-all opacity-80">
              {finding.severity} · {finding.rule_id}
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
