"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

import { screen } from "@/lib/links";

import { Icon, type IconName } from "./icons";

type Screen = Parameters<typeof screen>[1];
type Entry = readonly [Screen, string, IconName];

const GROUPS: readonly (readonly [string, readonly Entry[]])[] = [
  [
    "Understand",
    [
      ["", "Report", "report"],
      ["files", "Files", "files"],
      ["symbols", "Symbols", "symbols"],
      ["graph", "Graph", "graph"],
    ],
  ],
  [
    "Quality",
    [
      ["analysis", "Analysis", "analysis"],
      ["risk", "Risk", "risk"],
      ["trends", "Trends", "trends"],
    ],
  ],
  [
    "Assist",
    [
      ["ask", "Ask", "ask"],
      ["review", "Review", "review"],
      ["docs", "Documents", "docs"],
    ],
  ],
  ["History", [["snapshots", "Snapshots", "snapshots"]]],
];

const item =
  "flex items-center gap-2 rounded-lg px-3 py-1.5 whitespace-nowrap text-ink motion-safe:transition-colors hover:bg-accent/10 focus-visible:outline-2 focus-visible:outline-accent aria-[current=page]:bg-accent/20 aria-[current=page]:font-semibold";

/** The screen the address shows; one symbol belongs to the list of symbols. */
function useCurrent(): string {
  const part = (usePathname() ?? "").split("/")[3] ?? "";
  return part === "symbol" ? "symbols" : part;
}

/** A side bar on a wide screen, one row that scrolls sideways on a phone. */
export function RepoNav({ repoId, wanted }: { repoId: string; wanted?: string }) {
  const current = useCurrent();
  const bar = useRef<HTMLElement>(null);
  // on a phone the tabs scroll sideways, and the one the reader is on must be in sight
  useEffect(() => {
    bar.current?.querySelector('[aria-current="page"]')?.scrollIntoView?.({ block: "nearest", inline: "center" });
  }, [current]);
  return (
    <nav ref={bar} aria-label="Repository" className="flex gap-1 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible">
      <Link href="/" className={item}>
        <Icon name="repositories" />
        All repositories
      </Link>
      {GROUPS.map(([group, entries]) => (
        <div key={group} className="flex gap-1 lg:mt-3 lg:flex-col">
          <p className="hidden px-3 text-xs font-semibold tracking-wider text-muted uppercase lg:block">{group}</p>
          {entries.map(([name, label, icon]) => (
            <Link
              key={label}
              href={screen(repoId, name, name === "snapshots" ? {} : { snapshot: wanted })}
              aria-current={name === current ? "page" : undefined}
              className={item}
            >
              <Icon name={icon} />
              {label}
            </Link>
          ))}
        </div>
      ))}
    </nav>
  );
}
