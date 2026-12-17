import { TrendsScreen } from "@/components/trends-screen";

export default async function Page({ params }: { params: Promise<{ repoId: string }> }) {
  const { repoId } = await params;
  return <TrendsScreen repoId={repoId} />;
}
