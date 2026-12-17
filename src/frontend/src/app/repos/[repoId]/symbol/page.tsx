import { SymbolView } from "@/components/symbol-view";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ name?: string; snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { name, snapshot } = await searchParams;
  return <SymbolView repoId={repoId} name={name ?? ""} wanted={snapshot} />;
}
