/** Each analysis turns the API's answers into a sentence and some tables. */
import type { CallCycles, Clones, Contributors, Coupling, DeadCode, Dependencies, Hotspots } from "./api";
import { atLeast, HOTSPOTS } from "./hotspot-page";

/** Text, a number, or the name of a symbol to link to. */
export type Cell = string | number | { symbol: string };
export type TableData = { title: string; head: string[]; rows: Cell[][] };
export type Summary = { sentence: string; tables: TableData[] };
export type Analysis = { view: string; label: string; paths: string[]; describe: (answers: unknown[]) => Summary };

const symbol = (name: string): Cell => ({ symbol: name });
const table = (title: string, head: string[], rows: Cell[][]): TableData => ({ title, head, rows });
const arrows = (steps: unknown[] = []) => steps.join(" → ");

function deadCode([answer]: unknown[]): Summary {
  const found = answer as DeadCode;
  const rows = (symbols: DeadCode["unreachable_functions"] = []) =>
    symbols.map((each) => [symbol(each.fq_name), `${each.file_path}:${each.start_line}`]);
  return {
    sentence: `${found.unreachable_count} of ${found.total_symbols} symbols are never reached`,
    tables: [
      table("Functions", ["Name", "Where"], rows(found.unreachable_functions)),
      table("Classes", ["Name", "Where"], rows(found.unreachable_classes)),
      table(
        "Modules",
        ["Module", "Files", "Symbols"],
        (found.unreachable_modules ?? []).map((each) => [each.module, each.file_count, each.symbol_count]),
      ),
      table(
        "Imports",
        ["Where", "Never used"],
        (found.dead_imports ?? []).map((each) => [`${each.source_file}:${each.line}`, each.target]),
      ),
    ],
  };
}

function coupling([answer]: unknown[]): Summary {
  const found = answer as Coupling;
  const two = (value: number) => value.toFixed(2);
  return {
    sentence: `${found.total_modules} modules, average instability ${two(found.avg_instability)}, cohesion ${two(found.avg_cohesion)}`,
    tables: [
      table(
        "Modules",
        ["Module", "Instability", "Cohesion", "Used by", "Uses"],
        (found.modules ?? []).map((m) => [
          m.name,
          two(m.instability),
          two(m.cohesion),
          m.afferent_coupling,
          m.efferent_coupling,
        ]),
      ),
      table("Module cycles", ["Cycle"], (found.dependency_cycles ?? []).map((cycle) => [arrows(cycle as unknown[])])),
    ],
  };
}

function dependencies([answer]: unknown[]): Summary {
  const { total, items = [] } = answer as Dependencies;
  const notes = (item: NonNullable<Dependencies["items"]>[number]) =>
    [item.is_pinned ? "" : "not pinned", item.is_dev ? "development" : ""].filter(Boolean).join(", ");
  return {
    sentence: `${total} dependencies, ${items.filter((item) => !item.is_pinned).length} not pinned`,
    tables: [
      table(
        "Dependencies",
        ["Name", "Version", "Ecosystem", "File", "Notes"],
        items.map((item) => [item.name, item.version, item.ecosystem, item.file_path, notes(item)]),
      ),
    ],
  };
}

function clones([answer]: unknown[]): Summary {
  const found = answer as Clones;
  const exact = (found.exact_clone_groups ?? []).flatMap((group, position) =>
    (group.members ?? []).map((member) => [position + 1, symbol(member.fq_name), member.lines]),
  );
  return {
    sentence: `${found.total_functions_analyzed} functions compared: ${found.total_exact_clones} exact copies, ${found.total_near_clones} near copies`,
    tables: [
      table("Exact copies", ["Group", "Function", "Lines"], exact),
      table(
        "Near copies",
        ["Function", "Looks like", "Alike"],
        (found.near_clone_pairs ?? []).map((pair) => [
          symbol(pair.a.fq_name),
          symbol(pair.b.fq_name),
          `${Math.round(pair.similarity * 100)}%`,
        ]),
      ),
    ],
  };
}

function callCycles([answer]: unknown[]): Summary {
  const found = answer as CallCycles;
  return {
    sentence: `${found.total_cycles} cycles, ${found.direct_recursion_count} functions that call themselves`,
    tables: [
      table("Cycles", ["Calls", "Size"], (found.cycles ?? []).map((c) => [arrows(c.cycle_path), c.size])),
      table("Recursive", ["Function"], (found.direct_recursions ?? []).map((name) => [symbol(String(name))])),
    ],
  };
}

function hotspots([risky, people]: unknown[]): Summary {
  const spots = (risky as Hotspots).items ?? [];
  const authors = (people as Contributors).contributors ?? [];
  return {
    sentence: `${atLeast(spots.length)} hotspots, ${authors.length} contributors`,
    tables: [
      table(
        "Hotspots",
        ["Function", "Risk", "Commits", "Authors"],
        spots.map((s) => [symbol(s.fq_name), s.risk_score.toFixed(1), s.commit_count, s.author_count]),
      ),
      table(
        "Contributors",
        ["Author", "Commits", "Symbols", "Files"],
        authors.map((a) => [a.author, a.commit_count, a.symbol_count, a.file_count]),
      ),
    ],
  };
}

export const ANALYSES: Analysis[] = [
  { view: "dead-code", label: "Dead code", paths: ["dead-code"], describe: deadCode },
  { view: "coupling", label: "Coupling", paths: ["coupling"], describe: coupling },
  { view: "dependencies", label: "Dependencies", paths: ["dependencies"], describe: dependencies },
  { view: "clones", label: "Duplication", paths: ["clones"], describe: clones },
  { view: "call-cycles", label: "Call cycles", paths: ["call-cycles"], describe: callCycles },
  { view: "hotspots", label: "Hotspots", paths: [HOTSPOTS, "contributors"], describe: hotspots },
];
