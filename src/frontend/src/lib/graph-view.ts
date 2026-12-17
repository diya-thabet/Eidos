/** What part of the drawing is on screen: the middle of a square and the length of its side. */
import type { Circle } from "./graph-layout";

export type View = { x: number; y: number; size: number };
export type Point = { x: number; y: number };

const CLOSEST = 4;
const FURTHEST = 1500;

export const whole = (size: number): View => ({ x: size / 2, y: size / 2, size });

export const fit = (circle: Circle): View => ({ x: circle.x, y: circle.y, size: Math.round(circle.r * 210) / 100 });

export const viewBox = ({ x, y, size }: View) => `${x - size / 2} ${y - size / 2} ${size} ${size}`;

/** Closer (a factor below 1) or further, with `point` staying where it is on screen. */
export function zoomAt(view: View, point: Point, factor: number): View {
  const size = Math.min(FURTHEST, Math.max(CLOSEST, view.size * factor));
  const by = size / view.size;
  return { x: point.x + (view.x - point.x) * by, y: point.y + (view.y - point.y) * by, size };
}

/** A step of the way from `a` to `b`: the size changes by equal ratios, so the speed looks even. */
export function between(a: View, b: View, t: number): View {
  if (t <= 0) return a;
  if (t >= 1) return b;
  const size = a.size * (b.size / a.size) ** t;
  const share = a.size === b.size ? t : (size - a.size) / (b.size - a.size);
  return { x: a.x + (b.x - a.x) * share, y: a.y + (b.y - a.y) * share, size };
}

type Label = { x: number; y: number; width: number };

/** Names that do not print over one another: the earlier one, the outer folder, wins. */
export function apart<T extends Label>(labels: T[], height: number): T[] {
  const kept: T[] = [];
  for (const label of labels) {
    const clear = kept.every(
      (other) => Math.abs(other.y - label.y) >= height || Math.abs(other.x - label.x) * 2 >= other.width + label.width,
    );
    if (clear) kept.push(label);
  }
  return kept;
}
