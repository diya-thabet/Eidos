import MarkdownToJsx from "markdown-to-jsx";
import type { ComponentProps, ReactNode } from "react";

type Held = { children?: ReactNode };

/** The page already has its own first heading, so every heading of the text moves down one. */
const heading = (Tag: "h2" | "h3" | "h4" | "h5", size: string) =>
  function Heading({ children }: Held) {
    return <Tag className={`${size} mt-2 font-semibold break-words`}>{children}</Tag>;
  };

/** The text quotes the analysed code: no address in it becomes a link or a request. */
const Words = ({ children }: Held) => <span className="underline decoration-dotted">{children}</span>;
const Picture = ({ alt }: ComponentProps<"img">) => <span>{alt}</span>;

function Table({ children }: Held) {
  return (
    <div tabIndex={0} role="region" aria-label="Table" className="overflow-x-auto">
      <table className="w-full border-collapse text-sm [&_td]:border-b [&_td]:border-line [&_td]:px-3 [&_td]:py-1.5 [&_th]:border-b-2 [&_th]:border-line [&_th]:px-3 [&_th]:py-1.5 [&_th]:text-left">
        {children}
      </table>
    </div>
  );
}

function Block({ children }: Held) {
  return (
    <pre tabIndex={0} className="overflow-x-auto rounded-lg border border-line bg-paper p-3 text-sm">
      {children}
    </pre>
  );
}

const OPTIONS = {
  disableParsingRawHTML: true,
  forceBlock: true,
  wrapper: "div",
  forceWrapper: true,
  overrides: {
    h1: heading("h2", "text-2xl"),
    h2: heading("h3", "text-xl"),
    h3: heading("h4", "text-lg"),
    h4: heading("h5", "text-base"),
    a: Words,
    img: Picture,
    table: Table,
    pre: Block,
    ul: { props: { className: "list-disc pl-6" } },
    ol: { props: { className: "list-decimal pl-6" } },
    code: { props: { className: "rounded bg-ink/8 px-1 font-mono text-[0.9em] break-words" } },
    blockquote: { props: { className: "border-l-4 border-line pl-3 text-muted" } },
  },
} as const;

/** Markdown drawn as formatted text. Raw HTML stays text. */
export function Markdown({ text }: { text: string }) {
  return (
    <div className="flex flex-col gap-3 break-words">
      <MarkdownToJsx options={OPTIONS}>{text}</MarkdownToJsx>
    </div>
  );
}
