/** Code from the analysed repository: only ever text. */
export function SourceCode({ name, code }: { name: string; code: string }) {
  return (
    <pre
      tabIndex={0}
      aria-label={`Code of ${name}`}
      role="region"
      className="overflow-x-auto rounded-md border border-line p-3 text-sm"
    >
      <code>{code}</code>
    </pre>
  );
}
