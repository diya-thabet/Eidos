import { type NextRequest, NextResponse } from "next/server";

import { contentSecurityPolicy } from "@/lib/security";

/** A fresh nonce for every page, so that only this application's scripts run. */
export function proxy(request: NextRequest) {
  const nonce = btoa(crypto.randomUUID());
  const policy = contentSecurityPolicy(nonce, process.env.NODE_ENV === "development");
  const headers = new Headers(request.headers);
  headers.set("content-security-policy", policy);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("content-security-policy", policy);
  return response;
}

export const config = { matcher: ["/((?!api|_next/static|_next/image|.*\\.(?:svg|png)$).*)"] };
