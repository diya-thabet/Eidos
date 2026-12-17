/** Our own line icons: 24 units square, drawn in the text's colour, always beside words. */
const PATHS = {
  folder: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
  files: "M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8zM14 3v5h5M9 13h6M9 17h4",
  symbols: "M8 4 4 12l4 8M16 4l4 8-4 8M13 8l-2 8",
  connections: "M6 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM18 20a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM6 8v4a6 6 0 0 0 6 6h4",
  modules: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  report: "M5 20V10M12 20V4M19 20v-7",
  analysis: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
  graph: "M12 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM10.5 7.5 7.5 16.5M13.5 7.5l3 9",
  risk: "M12 4 2.5 20h19zM12 10v4M12 17h.01",
  trends: "M3 17l6-6 4 4 8-8M15 7h6v6",
  ask: "M4 5h16v11H9l-5 4zM9 10h6",
  review: "M5 12l4 4L19 6",
  docs: "M5 4h10l4 4v12H5zM9 11h6M9 15h6",
  snapshots: "M12 7v5l3 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z",
  repositories: "M5 4h14v16H7a2 2 0 0 1-2-2zM5 18a2 2 0 0 1 2-2h12",
  empty: "M4 13l3-8h10l3 8v6H4zM4 13h5a3 3 0 0 0 6 0h5",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, className = "size-4" }: { name: IconName; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={`shrink-0 fill-none stroke-current ${className}`}
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {/* the key is one of the names above, checked by the type */}
      {/* eslint-disable-next-line security/detect-object-injection */}
      <path d={PATHS[name]} />
    </svg>
  );
}
