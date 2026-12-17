import type { GraphLink } from "./graph-model";

function neighbours(links: GraphLink[]): Map<string, string[]> {
  const near = new Map<string, string[]>();
  const both = links.flatMap(({ from, to }) => [[from, to] as const, [to, from] as const]);
  for (const [at, next] of both) {
    const known = near.get(at);
    if (known) known.push(next);
    else near.set(at, [next]);
  }
  return near;
}

/** Walks back from the end to the start. */
function trace(cameFrom: Map<string, string>, end: string): string[] {
  const way = [end];
  for (let step = cameFrom.get(end); step !== undefined && step !== way.at(-1); step = cameFrom.get(step)) {
    way.push(step);
  }
  return way.reverse();
}

/** Notes where each symbol next to this one was reached from, the first time only. */
function reach(at: string, near: Map<string, string[]>, cameFrom: Map<string, string>, queue: string[]): void {
  for (const next of near.get(at) ?? []) {
    if (cameFrom.has(next)) continue;
    cameFrom.set(next, at);
    queue.push(next);
  }
}

/** The fewest links from one symbol to another, whichever way they point; empty if there is none. */
export function route(links: GraphLink[], from: string, to: string): string[] {
  const near = neighbours(links);
  // the start came from itself, which is where the walk back stops
  const cameFrom = new Map([[from, from]]);
  const queue = [from];
  for (const at of queue) {
    if (at === to) return trace(cameFrom, to);
    reach(at, near, cameFrom, queue);
  }
  return [];
}
