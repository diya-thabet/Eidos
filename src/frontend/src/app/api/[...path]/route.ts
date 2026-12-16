import { handle } from "@/lib/gateway";

type Context = { params: Promise<{ path: string[] }> };

async function pass(request: Request, { params }: Context) {
  return handle(request, (await params).path);
}

export { pass as DELETE, pass as GET, pass as PATCH, pass as POST, pass as PUT };
