import Link from "next/link";
import type { ReactNode } from "react";

/** The Eidos eye in Althabet's colours, drawn here so that it follows the theme. */
function Mark() {
  return (
    <svg viewBox="4 12 56 40" aria-hidden="true" className="h-10 w-14">
      <ellipse cx="32" cy="32" rx="24" ry="15" strokeWidth="1.8" opacity="0.25" className="stroke-accent fill-none" />
      <path d="M8 32C8 32 18 17 32 17s24 15 24 15-10 15-24 15S8 32 8 32z" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" className="stroke-accent fill-none" />
      <circle cx="32" cy="32" r="10" strokeWidth="2.5" className="stroke-ink fill-none" />
      <circle cx="32" cy="32" r="4.5" className="fill-ink" />
      <circle cx="30.5" cy="30.5" r="1.5" opacity="0.55" className="fill-paper" />
      <circle cx="14" cy="28" r="1.8" opacity="0.8" className="fill-accent" />
      <circle cx="14" cy="36" r="1.8" opacity="0.8" className="fill-accent" />
      <circle cx="50" cy="28" r="1.8" opacity="0.8" className="fill-accent" />
      <circle cx="50" cy="36" r="1.8" opacity="0.8" className="fill-accent" />
      <circle cx="32" cy="18.5" r="1.6" opacity="0.7" className="fill-accent" />
      <circle cx="32" cy="45.5" r="1.6" opacity="0.7" className="fill-accent" />
      <line x1="15.5" y1="28.5" x2="22.5" y2="30" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
      <line x1="15.5" y1="35.5" x2="22.5" y2="34" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
      <line x1="48.5" y1="28.5" x2="41.5" y2="30" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
      <line x1="48.5" y1="35.5" x2="41.5" y2="34" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
      <line x1="32" y1="20" x2="32" y2="22.5" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
      <line x1="32" y1="44" x2="32" y2="41.5" strokeWidth="1" opacity="0.45" strokeLinecap="round" className="stroke-accent fill-none" />
    </svg>
  );
}

export function BrandHeader({ children }: { children?: ReactNode }) {
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-paper/90 backdrop-blur">
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-3 px-4 py-2">
        <Link href="/" className="inline-flex items-center gap-2 text-ink">
          <Mark />
          <span className="text-2xl font-bold tracking-tight">Eidos</span>{" "}
          <span className="hidden text-sm text-muted sm:inline">developed by Althabet</span>
        </Link>
        {children}
      </div>
    </header>
  );
}
