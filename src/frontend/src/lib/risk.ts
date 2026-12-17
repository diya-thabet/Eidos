/** Five measures of where a codebase is fragile, each from 0 (nothing found) to 100. */
import type { CallCycles, Clones, Coupling, DeadCode, Hotspots } from "./api";

export type Level = "ok" | "warn" | "bad";
export type Risk = { label: string; value: number; level: Level; detail: string };

/** What a measure counted, and from where on it is worth a warning or worse. */
type Measured = { label: string; value: number; counted: number; warn: number; bad: number; detail: string };

const share = (part: number, whole: number) => (whole ? Math.round((part / whole) * 100) : 0);

function rate({ label, value, counted, warn, bad, detail }: Measured): Risk {
  const level = counted > bad ? "bad" : counted > warn ? "warn" : "ok";
  return { label, value: Math.min(100, value), level, detail };
}

/** The most the hotspots endpoint returns at once: a full page may not be all there is. */
export const HOTSPOT_PAGE = 500;

function hotspots({ items = [] }: Hotspots): Risk {
  const high = items.filter((item) => item.risk_score > 10).length;
  const detail = `${high}${high === HOTSPOT_PAGE ? " or more" : ""} high-risk functions`;
  return rate({ label: "Hotspots", value: high * 20, counted: high, warn: 0, bad: 3, detail });
}

function deadCode(found: DeadCode): Risk {
  const value = share(found.unreachable_count, found.total_symbols);
  const detail = `${found.unreachable_count} of ${found.total_symbols} symbols never reached`;
  return rate({ label: "Dead code", value, counted: value, warn: 10, bad: 30, detail });
}

function instability(found: Coupling): Risk {
  const value = Math.round(found.avg_instability * 100);
  const detail = `${value}% average over modules`;
  return rate({ label: "Instability", value, counted: value, warn: 50, bad: 70, detail });
}

/** The names of every function that has an exact or a near copy. */
function copied(found: Clones): Set<string> {
  const exact = (found.exact_clone_groups ?? []).flatMap((group) => group.members ?? []);
  const near = (found.near_clone_pairs ?? []).flatMap((pair) => [pair.a, pair.b]);
  return new Set([...exact, ...near].map((each) => each.fq_name));
}

function duplication(found: Clones): Risk {
  const count = copied(found).size;
  const value = share(count, found.total_functions_analyzed);
  const detail = `${count} of ${found.total_functions_analyzed} functions have a copy`;
  return rate({ label: "Duplication", value, counted: value, warn: 5, bad: 15, detail });
}

function cycles({ total_cycles: total }: CallCycles): Risk {
  return rate({ label: "Cycles", value: total * 25, counted: total, warn: 0, bad: 3, detail: `${total} call cycles` });
}

/** The answers of hotspots, dead-code, coupling, clones and call-cycles, in that order. */
export function risks(answers: unknown[]): Risk[] {
  const [spots, dead, coupled, clones, cycled] = answers;
  return [
    hotspots(spots as Hotspots),
    deadCode(dead as DeadCode),
    instability(coupled as Coupling),
    duplication(clones as Clones),
    cycles(cycled as CallCycles),
  ];
}
