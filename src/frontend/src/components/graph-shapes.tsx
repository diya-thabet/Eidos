import { memo } from "react";

import { heatColour, kindColour, NO_FIGURE } from "@/lib/graph-heat";
import type { Drawing, GroupCircle, NodeCircle } from "@/lib/graph-layout";
import type { GraphLink } from "@/lib/graph-model";
import { apart, type View } from "@/lib/graph-view";

export type Look = {
  /** Circles to keep bright; all of them when there is no choice to show. */
  bright?: Set<string>;
  shares?: Map<string, number>;
  lines: GraphLink[];
};

type Props = { drawing: Drawing; look: Look; view: View; pixels: number };

/** Radii on screen, in pixels: below these a circle is not drawn, or not named. */
const DRAWN = 1.2;
const NAMED_GROUP = 34;
const NAMED = 20;
/** The picture is wider than the view's square, so a little beyond it is on screen too. */
const BEYOND = 1.2;

function fill(node: NodeCircle, shares?: Map<string, number>): string {
  if (!shares) return kindColour(node.kind);
  const share = shares.get(node.id);
  return share === undefined ? NO_FIGURE : heatColour(share);
}

/** A name cut to what its circle can hold. */
function cut(text: string, pixels: number): string {
  const room = Math.floor(pixels / 7);
  return text.length > room ? `${text.slice(0, Math.max(1, room - 1))}…` : text;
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
        stroke="var(--accent)"
        strokeWidth={width}
        opacity={0.9}
      />
    );
  });
}

type NamesProps = { groups: GroupCircle[]; nodes: NodeCircle[]; scale: number; view: View };

/** Names keep one size on screen however far in the reader is, outlined to read over any circle. */
function Names({ groups, nodes, scale, view }: NamesProps) {
  const type = {
    textAnchor: "middle",
    fontSize: 12 / scale,
    fill: "currentColor",
    stroke: "var(--paper)",
    strokeWidth: 3 / scale,
    paintOrder: "stroke",
  } as const;
  // a circle larger than the picture has its name off screen
  const held = apart(
    groups
      .filter((group) => group.r * scale > NAMED_GROUP && group.r < view.size * 0.55)
      .map((group) => {
        const text = cut(group.label, group.r * scale * 1.6);
        return { id: group.id, text, x: group.x, y: group.y - group.r + 14 / scale, width: (text.length * 7) / scale };
      }),
    14 / scale,
  );
  return (
    <g pointerEvents="none">
      {nodes
        .filter((node) => node.r * scale > NAMED)
        .map((node) => (
          <text key={node.id} x={node.x} y={node.y + 4 / scale} {...type}>
            {cut(node.name, node.r * scale * 2)}
          </text>
        ))}
      {held.map((group) => (
        <text key={group.id} x={group.x} y={group.y} {...type} fontWeight={600}>
          {group.text}
        </text>
      ))}
    </g>
  );
}

function Circles({ drawing, look, view, pixels }: Props) {
  const scale = pixels / view.size;
  const reach = view.size * BEYOND;
  const onScreen = (c: { x: number; y: number; r: number }) =>
    c.r * scale >= DRAWN && Math.abs(c.x - view.x) - c.r < reach && Math.abs(c.y - view.y) - c.r < reach;
  const groups = drawing.groups.filter(onScreen);
  const nodes = drawing.nodes.filter((node) => look.bright?.has(node.id) || onScreen(node));

  return (
    <>
      {groups.map((group) => (
        <circle
          key={group.id}
          data-group={group.id}
          cx={group.x}
          cy={group.y}
          r={group.r}
          fill="var(--accent)"
          fillOpacity={0.07}
          stroke="var(--accent)"
          strokeOpacity={0.35}
          strokeWidth={1 / scale}
          className="motion-safe:transition-[fill-opacity] hover:[fill-opacity:0.14]"
        />
      ))}
      {nodes.map((node) => (
        <circle
          key={node.id}
          data-node={node.id}
          cx={node.x}
          cy={node.y}
          r={node.r}
          fill={fill(node, look.shares)}
          opacity={!look.bright || look.bright.has(node.id) ? 1 : 0.15}
          className="hover:stroke-ink"
          strokeWidth={2 / scale}
        />
      ))}
      <g pointerEvents="none">
        <Lines lines={look.lines} nodes={drawing.nodes} width={1.5 / scale} />
      </g>
      <Names groups={groups} nodes={nodes} scale={scale} view={view} />
    </>
  );
}

export const Shapes = memo(Circles);
