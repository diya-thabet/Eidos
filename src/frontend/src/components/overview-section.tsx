import type { Overview } from "@/lib/api";

import { Stat } from "./kit";
import { cell } from "./ui";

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
