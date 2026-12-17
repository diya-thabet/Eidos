"use client";

import type { MouseEvent } from "react";

import { heatColour, kindColour, NO_FIGURE } from "@/lib/graph-heat";
import type { Circle, Drawing, NodeCircle } from "@/lib/graph-layout";
import type { GraphLink } from "@/lib/graph-model";

export type Look = {
  /** Circles to keep bright; all of them when there is no choice to show. */
  bright?: Set<string>;
  shares?: Map<string, number>;
  lines: GraphLink[];
};

type Props = {
  drawing: Drawing;
  look: Look;
  focus?: Circle;
  onNode: (id: string) => void;
  onGroup: (id: string) => void;
};

/** A name is written only where its circle is large enough to hold some of it. */
const NAMED = 0.035;
const NAMED_GROUP = 0.06;

/** The last part of a namespace or a file path: the whole of it would cover its neighbours. */
const lastPart = (group: string) => group.split(group.includes("/") ? "/" : ".").at(-1);

/** Text in the theme's own colour, outlined in the page's, reads over any circle. */
const halo = (view: number) => ({ fill: "currentColor", stroke: "var(--paper)", strokeWidth: view / 300, paintOrder: "stroke" });

function fill(node: NodeCircle, shares?: Map<string, number>): string {
  if (!shares) return kindColour(node.kind);
  const share = shares.get(node.id);
  return share === undefined ? NO_FIGURE : heatColour(share);
}

function Lines({ lines, nodes, width }: { lines: GraphLink[]; nodes: NodeCircle[]; width: number }) {
  const at = new Map(nodes.map((node) => [node.id, node]));
  return lines.map((link) => {
    const from = at.get(link.from);
    const to = at.get(link.to);
    if (!from || !to) return null;
    return (
      <line
        key={`${link.from} ${link.type} ${link.to}`}
        x1={from.x}
        y1={from.y}
        x2={to.x}
        y2={to.y}
        stroke="currentColor"
        strokeWidth={width}
        opacity={0.8}
      />
    );
  });
}

export function GraphCanvas({ drawing, look, focus, onNode, onGroup }: Props) {
  const view = focus ? focus.r * 2 : drawing.size;
  const corner = focus ? `${focus.x - focus.r} ${focus.y - focus.r}` : "0 0";
  const named = (circle: Circle, share = NAMED) => circle.r > view * share;

  function clicked(event: MouseEvent<SVGSVGElement>) {
    const { node, group } = (event.target as SVGElement).dataset;
    if (node !== undefined) onNode(node);
    if (group !== undefined) onGroup(group);
  }

  return (
    <svg
      role="img"
      aria-label={`${drawing.nodes.length} symbols in circles`}
      viewBox={`${corner} ${view} ${view}`}
      className="max-h-[70vh] w-full cursor-pointer rounded-xl border border-line bg-surface shadow-sm"
      onClick={clicked}
    >
      {drawing.groups.map((group) => (
        <circle
          key={group.id}
          data-group={group.id}
          cx={group.x}
          cy={group.y}
          r={group.r}
          fill="currentColor"
          fillOpacity={0.06}
          stroke="currentColor"
          strokeOpacity={0.25}
          strokeWidth={view / 800}
        >
          <title>{group.id}</title>
        </circle>
      ))}
      {drawing.nodes.map((node) => (
        <circle
          key={node.id}
          data-node={node.id}
          cx={node.x}
          cy={node.y}
          r={node.r}
          fill={fill(node, look.shares)}
          opacity={!look.bright || look.bright.has(node.id) ? 1 : 0.15}
        >
          <title>{node.id}</title>
        </circle>
      ))}
      <g pointerEvents="none">
        <Lines lines={look.lines} nodes={drawing.nodes} width={view / 500} />
        {drawing.nodes.filter((node) => named(node)).map((node) => (
          <text key={node.id} x={node.x} y={node.y} fontSize={view / 70} textAnchor="middle" {...halo(view)}>
            {node.name}
          </text>
        ))}
        {drawing.groups.filter((group) => named(group, NAMED_GROUP)).map((group) => (
          <text
            key={group.id}
            x={group.x}
            y={group.y - group.r + view / 50}
            fontSize={view / 60}
            textAnchor="middle"
            {...halo(view)}
          >
            {lastPart(group.id)}
          </text>
        ))}
      </g>
    </svg>
  );
}
