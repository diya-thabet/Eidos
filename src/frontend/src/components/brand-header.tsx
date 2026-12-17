import Link from "next/link";

/** The Eidos emblem in Althabet's colours, drawn here so that it follows the theme. */
function Mark() {
  const side = "M425 20C205 20 30 245 30 490C30 715 190 860 400 955C500 1000 590 1012 668 992C600 996 520 975 440 945C240 850 80 690 80 490C80 270 230 42 425 42Z";
  return (
    <svg viewBox="0 0 850 1010" aria-hidden="true" className="h-12 w-10">
      <path className="fill-accent" d={side} />
      <path className="fill-accent" d={side} transform="matrix(-1 0 0 1 850 0)" />
      <path
        className="fill-none stroke-ink"
        strokeWidth="24"
        strokeLinejoin="round"
        strokeLinecap="round"
        d="M425 178L662 340V620L425 780L190 620V340ZM425 178L662 620H190ZM190 340H662L425 780ZM425 347L548 552H302ZM425 178V347M302 552L190 620M548 552L662 620"
      />
    </svg>
  );
}

export function BrandHeader() {
  return (
    <header className="mx-auto w-full max-w-4xl px-4 pt-4">
      <Link href="/" className="inline-flex items-center gap-2 text-ink">
        <Mark />
        <span className="font-serif text-2xl font-bold uppercase tracking-widest">Eidos</span>{" "}
        <span className="text-sm opacity-80">developed by Althabet</span>
      </Link>
    </header>
  );
}
