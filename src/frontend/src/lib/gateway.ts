/**
 * Passes the browser's requests on to the Eidos API (ADR 0003).
 *
 * The sign-in token lives in a cookie that page scripts cannot read; it is added here, on the server.
 */

type CookieName = string;
type Token = string;

const COOKIE: CookieName = "eidos_session";
const DEFAULT_API = "http://localhost:8000";

/** Where the API is, read when a request arrives so that one build serves any installation. */
export const apiBase = () => process.env.EIDOS_API_URL || DEFAULT_API;

/** Their answer carries the token in the body, so the page must not be able to ask for it. */
const BLOCKED = new Set(["auth/callback", "auth/google/callback"]);
const SIGN_IN = new Set(["auth/login", "auth/signup"]);
const CHANGES = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const REQUEST_HEADERS = ["accept", "content-type"];
const RESPONSE_HEADERS = ["content-type", "content-disposition"];

/** Where a request goes. The host is always the API's: only the path is taken from the browser. */
export function targetUrl(base: string, segments: string[], search: string): URL {
  if (segments.some((segment) => segment === "." || segment === "..")) {
    throw new Error("Path not allowed");
  }
  const url = new URL(base);
  const prefix = url.pathname.replace(/\/$/, "");
  url.pathname = `${prefix}/${segments.map(encodeURIComponent).join("/")}`;
  url.search = search;
  return url;
}

function refusal(status: number, detail: string): Response {
  return Response.json({ detail }, { status });
}

/** Did this request come from our own pages? Browsers send Origin with every change. */
function isOwnOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin || !URL.canParse(origin)) return false;
  return new URL(origin).host === request.headers.get("host");
}

export function sessionCookie(request: Request, token: Token, extra = ""): string {
  const secure = request.headers.get("x-forwarded-proto") === "https" ? "; Secure" : "";
  return `${COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax${extra}${secure}`;
}

export function cookieValue(request: Request, name: CookieName): string | undefined {
  const cookies = request.headers.get("cookie")?.split(";") ?? [];
  const found = cookies.map((c) => c.trim()).find((c) => c.startsWith(`${name}=`));
  return found?.slice(name.length + 1);
}

function copy(from: Headers, names: string[]): Headers {
  const headers = new Headers();
  for (const name of names) {
    const value = from.get(name);
    if (value) headers.set(name, value);
  }
  return headers;
}

async function forward(request: Request, url: URL): Promise<Response> {
  const headers = copy(request.headers, REQUEST_HEADERS);
  const token = cookieValue(request, COOKIE);
  if (token) headers.set("authorization", `Bearer ${token}`);
  const body = CHANGES.has(request.method) ? await request.arrayBuffer() : undefined;
  return fetch(url, { method: request.method, headers, body, redirect: "manual", cache: "no-store" });
}

/** Keeps the token in the cookie and answers with the rest. */
async function signedIn(request: Request, answer: Response): Promise<Response> {
  const { access_token: token, user } = await answer.json();
  return Response.json({ user }, { headers: { "set-cookie": sessionCookie(request, token) } });
}

/** Requests answered here, without asking the API. */
function answeredHere(request: Request, path: string): Response | undefined {
  if (BLOCKED.has(path)) return refusal(404, "Not found");
  if (CHANGES.has(request.method) && !isOwnOrigin(request)) {
    return refusal(403, "Request from another site refused");
  }
  if (path === "auth/logout") {
    const cleared = sessionCookie(request, "", "; Max-Age=0");
    return Response.json({ detail: "Signed out" }, { headers: { "set-cookie": cleared } });
  }
  return undefined;
}

/** The API's answer, with only the headers the page needs. */
function relay(answer: Response): Response {
  const empty = answer.status === 204 || answer.status === 304;
  return new Response(empty ? null : answer.body, {
    status: answer.status,
    headers: copy(answer.headers, RESPONSE_HEADERS),
  });
}

export async function handle(request: Request, segments: string[]): Promise<Response> {
  const path = segments.join("/");
  const local = answeredHere(request, path);
  if (local) return local;

  let url: URL;
  try {
    url = targetUrl(apiBase(), segments, new URL(request.url).search);
  } catch {
    return refusal(400, "Bad request path");
  }

  let answer: Response;
  try {
    answer = await forward(request, url);
  } catch (error) {
    console.error("Eidos API request failed", error);
    return refusal(502, "The Eidos API cannot be reached");
  }

  return SIGN_IN.has(path) && answer.ok ? signedIn(request, answer) : relay(answer);
}
