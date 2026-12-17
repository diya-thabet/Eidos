import type { Overview } from "@/lib/api";

import { Stat } from "./kit";
import { card, cell, hoverRow } from "./ui";

export function OverviewSection({ overview, files }: { overview: Overview; files: number }) {
  const kinds = Object.entries(overview.symbols_by_kind).sort((a, b) => Number(b[1]) - Number(a[1]));
  return (
    <section aria-labelledby="overview" className="flex flex-col gap-3">
      <h2 id="overview" className="text-xl font-semibold">
        Overview
      </h2>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Files" value={files} icon="files" />
        <Stat label="Symbols" value={overview.total_symbols} icon="symbols" />
        <Stat label="Connections" value={overview.total_edges} icon="connections" />
        <Stat label="Modules" value={overview.total_modules} icon="modules" />
      </dl>
      <div className={`${card} overflow-x-auto`}>
        <table aria-label="Symbols by kind" className="w-full">
          <thead>
            <tr>
              <th className={cell}>Kind</th>
              <th className={cell}>Count</th>
              <th aria-hidden="true" className={`${cell} w-full`} />
            </tr>
          </thead>
          <tbody>
            {kinds.map(([kind, count]) => (
              <tr key={kind} className={hoverRow}>
                <td className={cell}>{kind}</td>
                <td className={`${cell} tabular-nums`}>{String(count)}</td>
                <td aria-hidden="true" className={cell}>
                  {/* its share of the largest kind */}
                  <span
                    className="block h-1.5 rounded-full bg-accent motion-safe:transition-[width] motion-safe:duration-700 motion-safe:starting:!w-0"
                    style={{ width: `${(100 * Number(count)) / Number(kinds[0][1])}%` }}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
