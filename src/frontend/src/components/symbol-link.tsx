import Link from "next/link";

import { screen } from "@/lib/links";

export function SymbolLink({ repoId, name, wanted }: { repoId: string; name: string; wanted?: string }) {
  return (
    <Link href={screen(repoId, "symbol", { name, snapshot: wanted })} className="break-all underline">
      {name}
    </Link>
  );
}
