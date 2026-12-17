import Link from "next/link";

import { EmptyState } from "@/components/kit";

export default function NotFound() {
  return (
    <main className="mx-auto flex max-w-xl flex-col items-center gap-4 p-4 pt-16">
      <h1 className="text-3xl font-bold tracking-tight">Page not found</h1>
      <EmptyState title="There is nothing at this address">It may have been mistyped, or deleted.</EmptyState>
      <Link href="/" className="underline">
        Back to your repositories
      </Link>
    </main>
  );
}
