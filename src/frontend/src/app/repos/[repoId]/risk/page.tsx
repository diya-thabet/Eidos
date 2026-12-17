import { RiskScreen } from "@/components/risk-screen";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { snapshot } = await searchParams;
  return <RiskScreen repoId={repoId} wanted={snapshot} />;
}
