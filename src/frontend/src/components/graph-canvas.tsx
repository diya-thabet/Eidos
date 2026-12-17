"use client";

import { type KeyboardEvent, type MouseEvent, type PointerEvent, useEffect, useMemo, useRef, useState } from "react";

import type { Drawing } from "@/lib/graph-layout";
import { fit, viewBox, whole } from "@/lib/graph-view";

import { type Look, Shapes } from "./graph-shapes";
import { useCamera } from "./use-camera";

export type { Look };

type Props = {
  drawing: Drawing;
  look: Look;
  /** What the small circles are. */
  noun: string;
  /** A node to fly to, as when it was picked by name. */
  goto?: string;
  onNode: (id: string) => void;
};

const KEYS = new Map<string, [number, number]>([
  ["ArrowLeft", [-0.2, 0]],
  ["ArrowRight", [0.2, 0]],
  ["ArrowUp", [0, -0.2]],
  ["ArrowDown", [0, 0.2]],
]);

/** The folders holding the one in view, outermost first. */
function trail(drawing: Drawing, focus: string) {
  const groups = new Map(drawing.groups.map((group) => [group.id, group]));
  const way = [];
  for (let at = groups.get(focus); at; at = groups.get(at.parent)) way.unshift(at);
  return way;
}

const tool =
  "grid size-9 place-items-center rounded-lg border border-line bg-surface text-lg shadow-sm motion-safe:transition hover:border-accent focus-visible:outline-2 focus-visible:outline-accent";

/** A map of the code to move around in: click a circle to go into it, scroll to zoom, drag to move. */
export function GraphCanvas({ drawing, look, noun, goto, onNode }: Props) {
  const { svg, view, pixels, fly, zoom, pan, drag, dragged } = useCamera(drawing.size);
  const [focus, setFocus] = useState("");
  const tip = useRef<HTMLDivElement>(null);
  const way = useMemo(() => trail(drawing, focus), [drawing, focus]);

  useEffect(() => {
    const node = drawing.nodes.find((each) => each.id === goto);
    if (node) fly(fit({ ...node, r: Math.max(node.r * 6, 40) }));
  }, [goto, drawing, fly]);

  function enter(id: string) {
    const group = drawing.groups.find((each) => each.id === id);
    setFocus(group?.id ?? "");
    fly(group ? fit(group) : whole(drawing.size));
  }

  function clicked(event: MouseEvent<SVGSVGElement>) {
    if (dragged()) return;
    const { node, group } = (event.target as SVGElement).dataset;
    if (node !== undefined) onNode(node);
    else enter(group ?? "");
  }

  /** The name of what is under the pointer, beside it. */
  function hover(event: PointerEvent<SVGSVGElement>) {
    drag.onPointerMove(event);
    const { node, group } = (event.target as SVGElement).dataset;
    const box = tip.current!;
    const name = node ?? group;
    box.hidden = name === undefined;
    if (box.hidden) return;
    const around = event.currentTarget.getBoundingClientRect();
    box.textContent = name!;
    box.style.left = `${Math.min(event.clientX - around.left + 12, around.width / 2)}px`;
    box.style.top = `${event.clientY - around.top + 16}px`;
  }

  function keyed(event: KeyboardEvent) {
    const move = KEYS.get(event.key);
    if (move) pan(...move);
    else if (event.key === "+" || event.key === "=") zoom(0.6);
    else if (event.key === "-") zoom(1 / 0.6);
    else if (event.key === "Escape") enter(way.at(-2)?.id ?? "");
    else return;
    event.preventDefault();
  }

  return (
    <div className="flex flex-col gap-2">
      <nav aria-label="Zoomed into" className="flex min-h-7 flex-wrap items-center gap-1 text-sm">
        <button type="button" className="rounded px-2 py-0.5 hover:bg-accent/15" onClick={() => enter("")}>
          Everything
        </button>
        {way.map((group) => (
          <span key={group.id} className="flex items-center gap-1">
            <span aria-hidden="true" className="text-muted">
              /
            </span>
            <button type="button" className="rounded px-2 py-0.5 hover:bg-accent/15" onClick={() => enter(group.id)}>
              {group.label}
            </button>
          </span>
        ))}
      </nav>
      <div
        role="group"
        aria-label="Code map. Arrow keys move, plus and minus zoom, Escape goes out."
        tabIndex={0}
        onKeyDown={keyed}
        className="relative overflow-hidden rounded-xl border border-line bg-surface shadow-sm focus-visible:outline-2 focus-visible:outline-accent"
      >
        <svg
          ref={svg}
          role="img"
          aria-label={`${drawing.nodes.length} ${noun}s in circles`}
          viewBox={viewBox(view)}
          className="h-[calc(100vh-24rem)] min-h-96 w-full cursor-grab touch-none select-none active:cursor-grabbing"
          onClick={clicked}
          onPointerDown={drag.onPointerDown}
          onPointerMove={hover}
          onPointerLeave={() => (tip.current!.hidden = true)}
        >
          <Shapes drawing={drawing} look={look} view={view} pixels={pixels} />
        </svg>
        <div
          ref={tip}
          role="tooltip"
          hidden
          className="pointer-events-none absolute max-w-[50%] rounded-lg bg-ink px-2.5 py-1 text-xs break-all text-paper shadow-lg"
        />
        <div className="absolute right-3 bottom-3 flex flex-col gap-1.5">
          <button type="button" className={tool} aria-label="Zoom in" onClick={() => zoom(0.6)}>
            +
          </button>
          <button type="button" className={tool} aria-label="Zoom out" onClick={() => zoom(1 / 0.6)}>
            −
          </button>
          <button type="button" className={tool} aria-label="Show all" onClick={() => enter("")}>
            ⤢
          </button>
        </div>
      </div>
    </div>
  );
}
