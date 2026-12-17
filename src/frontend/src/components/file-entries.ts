export type Entry = { name: string; path: string; folder: boolean };

/** The folders, then the files, directly inside `folder` ("" is the top). */
export function entriesIn(paths: string[], folder: string): Entry[] {
  const prefix = folder ? `${folder}/` : "";
  const found = new Map<string, Entry>();
  for (const path of paths) {
    if (!path.startsWith(prefix)) continue;
    const [name, ...deeper] = path.slice(prefix.length).split("/");
    const isFolder = deeper.length > 0;
    found.set(`${name}${isFolder ? "/" : ""}`, { name, path: prefix + name, folder: isFolder });
  }
  return [...found.values()].sort((a, b) => Number(b.folder) - Number(a.folder) || a.name.localeCompare(b.name));
}
