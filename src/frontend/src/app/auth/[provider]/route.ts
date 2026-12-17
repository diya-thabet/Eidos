import { start } from "@/lib/oauth";

type Context = { params: Promise<{ provider: string }> };

export async function GET(_request: Request, { params }: Context) {
  return start((await params).provider);
}
