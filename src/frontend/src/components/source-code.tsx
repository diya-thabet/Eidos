/** Code from the analysed repository: only ever text. */
export function SourceCode({ name, code }: { name: string; code: string }) {
  return (
    <pre
      tabIndex={0}
      aria-label={`Code of ${name}`}
      role="region"
      className="overflow-x-auto rounded-xl border border-line bg-surface p-4 text-sm leading-relaxed shadow-sm"
    >
      <code>{code}</code>
    </pre>
  );
}
