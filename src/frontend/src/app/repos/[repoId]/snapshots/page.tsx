import { SnapshotList } from "@/components/snapshot-list";

export default async function Page({ params }: { params: Promise<{ repoId: string }> }) {
  const { repoId } = await params;
  return <SnapshotList repoId={repoId} />;
}
