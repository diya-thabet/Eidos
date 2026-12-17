import { api, type Coupling, type SourceFile, type SymbolDetail } from "./api";
import { joined, type Graph, type GraphLink, type GraphNode } from "./graph-model";

/** The most rows one request may ask for. */
const PAGE = 1000;
/** How many requests are made for one kind of symbol, and of link: a call graph has far more links. */
export const SYMBOL_PAGES = 5;
const LINK_PAGES = 25;

export const VIEWS = ["map", "functions", "types", "calls", "modules", "all"] as const;
export type View = (typeof VIEWS)[number];

type Wanted = { kinds: string[]; links: string[]; connectedOnly?: boolean };

const WANTED = new Map<View, Wanted>([
  ["functions", { kinds: ["method", "function", "constructor"], links: ["calls"] }],
  ["types", { kinds: ["class", "interface", "struct", "enum"], links: ["inherits", "implements", "uses"] }],
  ["calls", { kinds: ["method", "function", "constructor"], links: ["calls"], connectedOnly: true }],
  [
    "all",
    {
      kinds: ["class", "interface", "struct", "enum", "method", "function", "constructor"],
      links: ["inherits", "implements", "uses", "calls"],
    },
  ],
]);

type EdgeRow = { source_fq_name: string; target_fq_name: string; edge_type: string };
type Listed<T> = { rows: T[]; note?: string };

/** Page after page of one list, up to the limit; says what was left out. */
async function all<T>(path: string, what: string, pages: number): Promise<Listed<T>> {
  const rows: T[] = [];
  let total = 0;
  for (let page = 0; page < pages; page++) {
    const answer = await api<{ items: T[]; total: number }>(`${path}&limit=${PAGE}&offset=${page * PAGE}`);
    rows.push(...answer.items);
    total = answer.total;
    if (!answer.items.length || rows.length >= total) return { rows };
  }
  return { rows, note: `${rows.length} of ${total} ${what} shown` };
}

const asNode = (symbol: SymbolDetail): GraphNode => ({
  id: symbol.fq_name,
  name: symbol.name,
  kind: symbol.kind,
  group: symbol.namespace || symbol.file_path,
  size: Math.max(1, symbol.end_line - symbol.start_line + 1),
  at: { file: symbol.file_path, start: symbol.start_line, end: symbol.end_line },
});

const asLink = (edge: EdgeRow): GraphLink => ({
  from: edge.source_fq_name,
  to: edge.target_fq_name,
  type: edge.edge_type,
});

/** Overloads share a name: one circle stands for them. */
const unique = (nodes: GraphNode[]) => [...new Map(nodes.map((node) => [node.id, node])).values()];

async function symbolGraph(at: string, wanted: Wanted): Promise<Graph> {
  const [symbols, edges] = await Promise.all([
    Promise.all(wanted.kinds.map((kind) => all<SymbolDetail>(`${at}/symbols?kind=${kind}`, `${kind} symbols`, SYMBOL_PAGES))),
    Promise.all(wanted.links.map((type) => all<EdgeRow>(`${at}/edges?edge_type=${type}`, `${type} links`, LINK_PAGES))),
  ]);
  const nodes = unique(symbols.flatMap((list) => list.rows).map(asNode));
  const links = joined(nodes, edges.flatMap((list) => list.rows).map(asLink));
  const ends = new Set(links.flatMap((link) => [link.from, link.to]));
  return {
    nodes: wanted.connectedOnly ? nodes.filter((node) => ends.has(node.id)) : nodes,
    links,
    notes: [...symbols, ...edges].flatMap((list) => list.note ?? []),
  };
}

async function moduleGraph(at: string): Promise<Graph> {
  const { modules } = await api<Coupling>(`${at}/coupling`);
  const nodes = modules.map((module) => ({
    id: module.name,
    name: module.name.split(".").at(-1) || module.name,
    kind: "module",
    group: "modules",
    size: Math.max(1, module.symbol_count),
  }));
  const links = modules.flatMap((module) =>
    module.depends_on.map((to) => ({ from: module.name, to, type: "depends on" })),
  );
  return { nodes, links: joined(nodes, links), notes: [] };
}

/** Every file, sized by its bytes: one request, so the map is complete however large the repository. */
async function fileGraph(at: string): Promise<Graph> {
  const files = await api<SourceFile[]>(`${at}/files`);
  const nodes = files.map((file) => ({
    id: file.path,
    name: file.path.split("/").at(-1)!,
    kind: "file",
    group: "files",
    size: Math.max(1, file.size_bytes),
    at: { file: file.path, start: 0, end: 0 },
  }));
  return { nodes, links: [], notes: [] };
}

export function loadGraph(at: string, view: View): Promise<Graph> {
  if (view === "map") return fileGraph(at);
  const wanted = WANTED.get(view);
  return wanted ? symbolGraph(at, wanted) : moduleGraph(at);
}
