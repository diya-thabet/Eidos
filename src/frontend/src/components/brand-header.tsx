import Link from "next/link";

/** The Althabet mark, drawn here so that it follows the theme: ink below, green above. */
function Mark() {
  return (
    <svg viewBox="0 0 120 120" aria-hidden="true" className="size-9">
      <g transform="translate(-6.78 -2.61) scale(1.0435)">
        <path className="fill-ink" d="M18 64 H102 A42 42 0 0 1 18 64 Z" />
        <path
          className="fill-accent"
          d="M60 14 Q64 14 66.5 18.5 L83 47 Q86 54 78 54 H42 Q34 54 37 47 L53.5 18.5 Q56 14 60 14 Z"
        />
      </g>
    </svg>
  );
}

export function BrandHeader() {
  return (
    <header className="mx-auto w-full max-w-4xl px-4 pt-4">
      <Link href="/" className="inline-flex items-center gap-2 text-ink">
        <Mark />
        <span className="text-xl font-bold">Eidos</span>{" "}
        <span className="text-sm opacity-80">by Althabet</span>
      </Link>
    </header>
  );
}
