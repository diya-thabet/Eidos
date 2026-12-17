export type GraphNode = {
  id: string;
  name: string;
  kind: string;
  /** The circle it is drawn inside: a namespace, or the file when there is none. */
  group: string;
  /** How big to draw it. */
  size: number;
  /** Where its code is; modules have none. */
  at?: { file: string; start: number; end: number };
};

export type GraphLink = { from: string; to: string; type: string };

export type Graph = { nodes: GraphNode[]; links: GraphLink[]; notes: string[] };

/** Only links that can be drawn: both ends are on show. The same link made twice is one line. */
export function joined(nodes: GraphNode[], links: GraphLink[]): GraphLink[] {
  const shown = new Set(nodes.map((node) => node.id));
  const drawable = links.filter((link) => shown.has(link.from) && shown.has(link.to));
  return [...new Map(drawable.map((link) => [JSON.stringify([link.from, link.type, link.to]), link])).values()];
}
