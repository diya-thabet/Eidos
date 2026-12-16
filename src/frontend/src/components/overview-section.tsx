import type { Overview } from "@/lib/api";

import { card, cell } from "./ui";

function Total({ label, value }: { label: string; value: number }) {
  return (
    <div className={card}>
      <dt className="text-sm opacity-80">{label}</dt>
      <dd className="text-2xl font-semibold">{value}</dd>
    </div>
  );
}

export function OverviewSection({ overview, files }: { overview: Overview; files: number }) {
  const kinds = Object.entries(overview.symbols_by_kind).sort((a, b) => Number(b[1]) - Number(a[1]));
  return (
    <section aria-labelledby="overview" className="flex flex-col gap-3">
      <h2 id="overview" className="text-xl font-semibold">
        Overview
      </h2>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Total label="Files" value={files} />
        <Total label="Symbols" value={overview.total_symbols} />
        <Total label="Connections" value={overview.total_edges} />
        <Total label="Modules" value={overview.total_modules} />
      </dl>
      <table aria-label="Symbols by kind">
        <thead>
          <tr>
            <th className={cell}>Kind</th>
            <th className={cell}>Count</th>
          </tr>
        </thead>
        <tbody>
          {kinds.map(([kind, count]) => (
            <tr key={kind}>
              <td className={cell}>{kind}</td>
              <td className={cell}>{String(count)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
