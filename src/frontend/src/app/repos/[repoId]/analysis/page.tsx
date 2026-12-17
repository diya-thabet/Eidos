import { AnalysisScreen } from "@/components/analysis-screen";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ view?: string; snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { view, snapshot } = await searchParams;
  return <AnalysisScreen repoId={repoId} view={view ?? ""} wanted={snapshot} />;
}
