/** Parts that every screen shares. Looks live here and in ui.ts, not in the screens. */
import type { ReactNode } from "react";

import { Icon, type IconName } from "./icons";
import { card, enter } from "./ui";

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex flex-col gap-3">
      <p role="status" className="text-sm text-muted">
        {label}
      </p>
      <div aria-hidden="true" className="flex flex-col gap-3 motion-safe:animate-pulse">
        <div className="h-20 rounded-xl bg-ink/8" />
        <div className="h-4 w-2/3 rounded bg-ink/8" />
        <div className="h-4 w-1/2 rounded bg-ink/8" />
      </div>
    </div>
  );
}

export function Stat({ label, value, icon }: { label: string; value: ReactNode; icon: IconName }) {
  return (
    // a definition list takes nothing but terms and definitions inside this box
    <div className={`${card} ${enter} relative`}>
      <dt className="pr-12 text-sm text-muted">
        {label}
        <span className="absolute top-4 right-4 rounded-lg bg-accent/15 p-2 text-accent">
          <Icon name={icon} className="size-5" />
        </span>
      </dt>
      <dd className="mt-1 text-3xl font-semibold tracking-tight tabular-nums">{value}</dd>
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className={`${enter} flex flex-col items-center gap-2 rounded-xl border border-dashed border-line p-10 text-center`}>
      <Icon name="empty" className="size-10 text-accent" />
      <p className="text-lg font-semibold">{title}</p>
      <p className="max-w-md text-sm text-muted">{children}</p>
    </div>
  );
}

const TONES = {
  good: "bg-green-600/15 text-green-800 dark:text-green-300",
  busy: "bg-amber-500/20 text-amber-900 dark:text-amber-200",
  bad: "bg-red-600/15 text-red-800 dark:text-red-300",
  quiet: "bg-ink/8 text-muted",
} as const;

export function Badge({ tone, children }: { tone: keyof typeof TONES; children: ReactNode }) {
  // eslint-disable-next-line security/detect-object-injection -- the key is one of the names above
  return <span className={`${TONES[tone]} inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold`}>{children}</span>;
}
