import { GraphScreen } from "@/components/graph-screen";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { snapshot } = await searchParams;
  return <GraphScreen repoId={repoId} wanted={snapshot} />;
}
