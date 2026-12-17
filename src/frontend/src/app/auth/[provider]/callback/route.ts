import { finish } from "@/lib/oauth";

type Context = { params: Promise<{ provider: string }> };

export async function GET(request: Request, { params }: Context) {
  return finish(request, (await params).provider);
}
