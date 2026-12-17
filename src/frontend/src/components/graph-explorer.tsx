"use client";

import { useMemo, useState } from "react";

import type { Graph, GraphLink } from "@/lib/graph-model";
import { rollUp } from "@/lib/graph-heat";
import { layout } from "@/lib/graph-layout";
import { route } from "@/lib/graph-path";
import { plural } from "@/lib/plural";

import { GraphCanvas } from "./graph-canvas";
import { GraphDetails } from "./graph-details";
import { GraphFind } from "./graph-find";
import { GraphRoute, type Ends } from "./graph-route";
import { secondary } from "./ui";

type Props = {
  repoId: string;
  wanted?: string;
  graph: Graph;
  /** What one circle stands for. */
  noun: "symbol" | "module";
  shares?: Map<string, number>;
};

const touching = (links: GraphLink[], id: string) => links.filter((link) => link.from === id || link.to === id);

/** The links from each step of a path to the next, whichever way they point. */
function along(links: GraphLink[], way: string[]): GraphLink[] {
  const next = new Map(way.slice(1).map((to, step) => [way.at(step)!, to]));
  return links.filter((link) => next.get(link.from) === link.to || next.get(link.to) === link.from);
}

function matching(graph: Graph, text: string) {
  const wanted = text.trim().toLowerCase();
  return wanted ? graph.nodes.filter((node) => node.id.toLowerCase().includes(wanted)) : [];
}

/** What stands out, and which links are drawn: the path, else the search, else the selection. */
function looking(links: GraphLink[], way: string[], found: string[] | undefined, picked: string) {
  if (way.length) return { bright: new Set(way), lines: along(links, way) };
  if (found) return { bright: new Set(found), lines: [] };
  if (!picked) return { lines: [] };
  const lines = touching(links, picked);
  return { bright: new Set([picked, ...lines.flatMap((link) => [link.from, link.to])]), lines };
}

export function GraphExplorer({ repoId, wanted, graph, noun, shares }: Props) {
  const [picked, setPicked] = useState("");
  const [zoomed, setZoomed] = useState("");
  const [text, setText] = useState("");
  const [ends, setEnds] = useState<Ends>({ from: "", to: "" });
  const drawing = useMemo(() => layout(graph.nodes), [graph]);
  const coloured = useMemo(() => shares && rollUp(shares, graph.nodes.map((each) => each.id)), [shares, graph]);

  // a pick ends the search, or the search's highlight would hide what was picked
  function pick(id: string) {
    setPicked(id);
    setText("");
  }

  const node = graph.nodes.find((candidate) => candidate.id === picked);
  const shown = new Set(graph.nodes.map((candidate) => candidate.id));
  const way = shown.has(ends.from) && shown.has(ends.to) ? route(graph.links, ends.from, ends.to) : [];
  const matches = matching(graph, text);
  const look = looking(graph.links, way, text ? matches.map((match) => match.id) : undefined, node ? picked : "");
  const focus = drawing.groups.find((group) => group.id === zoomed);

  return (
    <>
      <p>
        {plural(graph.nodes.length, noun)}, {plural(graph.links.length, "connection")}
      </p>
      <GraphFind text={text} matches={matches} onText={setText} onPick={pick} />
      <GraphRoute nodes={graph.nodes} ends={ends} way={way} onEnds={setEnds} />
      {focus && (
        <button type="button" className={`${secondary} self-start`} onClick={() => setZoomed("")}>
          Show all
        </button>
      )}
      <GraphCanvas
        drawing={drawing}
        look={{ ...look, shares: coloured }}
        focus={focus}
        onNode={setPicked}
        onGroup={setZoomed}
      />
      {node && (
        <GraphDetails
          repoId={repoId}
          wanted={wanted}
          node={node}
          connections={touching(graph.links, node.id).length}
        />
      )}
    </>
  );
}
