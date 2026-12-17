import { hierarchy, pack, type HierarchyCircularNode } from "d3-hierarchy";

import type { GraphNode } from "./graph-model";

export type Circle = { id: string; x: number; y: number; r: number };
export type NodeCircle = Circle & GraphNode;
export type Drawing = { size: number; nodes: NodeCircle[]; groups: Circle[] };

export const SIZE = 1000;

type Branch = { id: string; node?: GraphNode; children?: Branch[] };

const circle = ({ x, y, r, data }: HierarchyCircularNode<Branch>): Circle => ({ id: data.id, x, y, r });

function tree(nodes: GraphNode[]): Branch {
  const groups = new Map<string, Branch[]>();
  for (const node of nodes) {
    const members = groups.get(node.group);
    if (members) members.push({ id: node.id, node });
    else groups.set(node.group, [{ id: node.id, node }]);
  }
  return { id: "", children: [...groups].map(([id, children]) => ({ id, children })) };
}

/** Circles inside circles: one per symbol, inside one per namespace or file. */
export function layout(nodes: GraphNode[]): Drawing {
  if (!nodes.length) return { size: SIZE, nodes: [], groups: [] };
  const root = hierarchy(tree(nodes))
    .sum((branch) => branch.node?.size ?? 0)
    .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
  const packed = pack<Branch>().size([SIZE, SIZE]).padding(3)(root);
  return {
    size: SIZE,
    groups: (packed.children ?? []).map(circle),
    nodes: packed.leaves().map((leaf) => ({ ...leaf.data.node!, ...circle(leaf) })),
  };
}
