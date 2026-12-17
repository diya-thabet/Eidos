import { hierarchy, pack, type HierarchyCircularNode } from "d3-hierarchy";

import type { GraphNode } from "./graph-model";

export type Circle = { id: string; x: number; y: number; r: number };
export type NodeCircle = Circle & GraphNode;
/** A folder or a file: its short name, and the one holding it. */
export type GroupCircle = Circle & { label: string; parent: string };
export type Drawing = { size: number; nodes: NodeCircle[]; groups: GroupCircle[] };

export const SIZE = 1000;

type Branch = { id: string; label: string; node?: GraphNode; children?: Branch[] };

/** Where a node lives: the folders and file of its code, or the parts of its name. */
function pathOf(node: GraphNode): string[] {
  // a file is a circle itself, held by its folders
  if (node.kind === "file") return node.at!.file.split("/").slice(0, -1);
  if (node.at) return node.at.file.split("/");
  const parts = node.id.split(".").slice(0, -1);
  return parts.length ? parts : [node.group];
}

/** The branch called `label` inside `parent`, made the first time it is asked for. */
function inside(parent: Branch, label: string, known: Map<string, Branch>): Branch {
  const id = parent.id ? `${parent.id}/${label}` : label;
  let found = known.get(id);
  if (!found) {
    found = { id, label, children: [] };
    known.set(id, found);
    parent.children!.push(found);
  }
  return found;
}

/** A folder holding nothing but one folder is drawn as one circle with both names. */
function joinedUp(branch: Branch): Branch {
  if (!branch.children) return branch;
  const [only, ...others] = branch.children;
  if (only?.children && !others.length && branch.id) {
    return joinedUp({ ...only, label: `${branch.label}/${only.label}` });
  }
  return { ...branch, children: branch.children.map(joinedUp) };
}

function tree(nodes: GraphNode[]): Branch {
  const root: Branch = { id: "", label: "", children: [] };
  const known = new Map<string, Branch>();
  for (const node of nodes) {
    const holder = pathOf(node).reduce((parent, part) => inside(parent, part, known), root);
    holder.children!.push({ id: node.id, label: node.name, node });
  }
  return joinedUp(root);
}

const circle = ({ x, y, r, data }: HierarchyCircularNode<Branch>): Circle => ({ id: data.id, x, y, r });

/** Circles inside circles: folders, then files, then one circle per symbol. */
export function layout(nodes: GraphNode[]): Drawing {
  if (!nodes.length) return { size: SIZE, nodes: [], groups: [] };
  const root = hierarchy(tree(nodes))
    .sum((branch) => branch.node?.size ?? 0)
    .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
  const all = pack<Branch>().size([SIZE, SIZE]).padding(2)(root).descendants().slice(1);
  return {
    size: SIZE,
    // outer before inner, so that drawing them in order stacks them rightly
    groups: all
      .filter((each) => !each.data.node)
      .map((each) => ({ ...circle(each), label: each.data.label, parent: each.parent!.data.id })),
    nodes: all.filter((each) => each.data.node).map((each) => ({ ...each.data.node!, ...circle(each) })),
  };
}
