import { ReviewScreen } from "@/components/review-screen";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { snapshot } = await searchParams;
  return <ReviewScreen repoId={repoId} wanted={snapshot} />;
}
