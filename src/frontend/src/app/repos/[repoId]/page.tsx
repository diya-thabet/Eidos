import { RepositoryReport } from "@/components/repository-report";

export default async function Page({ params }: { params: Promise<{ repoId: string }> }) {
  const { repoId } = await params;
  return <RepositoryReport repoId={repoId} />;
}
