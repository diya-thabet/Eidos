/** Addresses of the screens of one repository. */
export function screen(repoId: string, name: "" | "files" | "symbols" | "symbol" | "graph" | "snapshots" | "analysis" | "ask" | "review" | "docs" | "risk" | "trends", query = {}) {
  const path = `/repos/${encodeURIComponent(repoId)}${name && `/${name}`}`;
  const given = Object.entries(query).filter((entry): entry is [string, string] => Boolean(entry[1]));
  return given.length ? `${path}?${new URLSearchParams(given)}` : path;
}
