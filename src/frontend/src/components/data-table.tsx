import Link from "next/link";

import type { Cell, TableData } from "@/lib/analyses";
import { screen } from "@/lib/links";

import { card, cell, hoverRow } from "./ui";

const SHOWN = 100;

type Where = { repoId: string; wanted?: string };

/** Names and paths come from the analysed code: text, or a link built here. */
function Value({ value, repoId, wanted }: Where & { value: Cell }) {
  if (typeof value !== "object") return value;
  return (
    <Link href={screen(repoId, "symbol", { name: value.symbol, snapshot: wanted })} className="underline">
      {value.symbol}
    </Link>
  );
}

export function DataTable({ data, repoId, wanted }: Where & { data: TableData }) {
  const more = data.rows.length - SHOWN;
  return (
    <section className="flex flex-col gap-1">
      <h2 className="text-xl font-semibold">{data.title}</h2>
      <div className={`${card} overflow-x-auto`} tabIndex={0} role="group" aria-label={`${data.title}, scrollable`}>
        <table aria-label={data.title} className="w-full">
          <thead>
            <tr>
              {data.head.map((heading) => (
                <th key={heading} className={cell}>
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.slice(0, SHOWN).map((row, position) => (
              <tr key={position} className={hoverRow}>
                {row.map((value, column) => (
                  // names and paths stay whole: the table scrolls sideways instead
                  <td key={column} className={`${cell} pr-4 whitespace-nowrap`}>
                    <Value value={value} repoId={repoId} wanted={wanted} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {more > 0 && <p>and {more} more</p>}
    </section>
  );
}
