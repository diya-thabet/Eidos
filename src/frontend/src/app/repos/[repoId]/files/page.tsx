import { FileBrowser } from "@/components/file-browser";

type Props = {
  params: Promise<{ repoId: string }>;
  searchParams: Promise<{ path?: string; snapshot?: string }>;
};

export default async function Page({ params, searchParams }: Props) {
  const { repoId } = await params;
  const { path, snapshot } = await searchParams;
  return <FileBrowser repoId={repoId} path={path ?? ""} wanted={snapshot} />;
}
