/**
 * Sign-in with GitHub or Google (ADR 0003).
 *
 * The browser visits these addresses itself, not through /api: the provider's answer carries the
 * token, which goes into the session cookie here and never to page scripts.
 */
import { apiBase, cookieValue, sessionCookie, targetUrl } from "./gateway";

type Provider = { name: string; start: string[]; finish: string[] };

const PROVIDERS = new Map<string, Provider>([
  ["github", { name: "GitHub", start: ["auth", "login"], finish: ["auth", "callback"] }],
  ["google", { name: "Google", start: ["auth", "google", "login"], finish: ["auth", "google", "callback"] }],
]);

/** A provider's name in an address: `github`. Anything else is answered "not found". */
type ProviderId = string;
/** What the sign-in page is told; it has the words for each. */
export type Problem = "cancelled" | "refused" | "unavailable" | "unreachable";

export type Offered = { id: ProviderId; name: string };

/** The cookie in which the API remembers which browser started a sign-in. */
const stateCookie = (provider: ProviderId) => `eidos_oauth_state_${provider}`;

/** How long to wait for the API: less when the sign-in page is only asking which buttons to show. */
const SIGNING_IN = 15_000;
const PROBING = 3_000;

const ask = (url: URL, wait: number, headers: Record<string, string> = {}) =>
  fetch(url, { headers, redirect: "manual", cache: "no-store", signal: AbortSignal.timeout(wait) });

function go(location: string, cookies: string[] = []): Response {
  const headers = new Headers({ location, "cache-control": "no-store" });
  for (const cookie of cookies) headers.append("set-cookie", cookie);
  return new Response(null, { status: 302, headers });
}

/** Back to the sign-in page, which says what went wrong in its own words. */
const again = (error: Problem, cookies: string[] = []) => go(`/login?error=${error}`, cookies);

const unknown = () => new Response("Not found", { status: 404 });

/** The API's redirect to the provider, or nothing when it is not set up. */
async function authorization(provider: Provider, wait: number): Promise<Response | undefined> {
  const answer = await ask(targetUrl(apiBase(), provider.start, ""), wait);
  return answer.status === 302 && answer.headers.has("location") ? answer : undefined;
}

export async function start(id: ProviderId): Promise<Response> {
  const provider = PROVIDERS.get(id);
  if (!provider) return unknown();
  try {
    const answer = await authorization(provider, SIGNING_IN);
    if (!answer) return again("unavailable");
    const state = answer.headers.getSetCookie().filter((cookie) => cookie.startsWith(`${stateCookie(id)}=`));
    return go(answer.headers.get("location")!, state);
  } catch (error) {
    console.error("Eidos API request failed", error);
    return again("unreachable");
  }
}

/** The token for the provider's answer, or nothing when the API refuses it. */
async function exchange(request: Request, id: ProviderId, provider: Provider): Promise<string | undefined> {
  const given = new URL(request.url).searchParams;
  const search = new URLSearchParams({ code: given.get("code")!, state: given.get("state") ?? "" });
  const state = cookieValue(request, stateCookie(id));
  const headers: Record<string, string> = state ? { cookie: `${stateCookie(id)}=${state}` } : {};
  const answer = await ask(targetUrl(apiBase(), provider.finish, `?${search}`), SIGNING_IN, headers);
  return answer.ok ? (await answer.json()).access_token : undefined;
}

export async function finish(request: Request, id: ProviderId): Promise<Response> {
  const provider = PROVIDERS.get(id);
  if (!provider) return unknown();
  const spent = `${stateCookie(id)}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`;
  if (!new URL(request.url).searchParams.get("code")) return again("cancelled", [spent]);
  try {
    const token = await exchange(request, id, provider);
    return token ? go("/", [sessionCookie(request, token), spent]) : again("refused", [spent]);
  } catch (error) {
    console.error("Eidos API request failed", error);
    return again("unreachable", [spent]);
  }
}

/** The providers to show on the sign-in page: those the API will redirect to. */
export async function offered(): Promise<Offered[]> {
  const found = await Promise.all(
    [...PROVIDERS].map(async ([id, provider]) => {
      const ready = await authorization(provider, PROBING).catch(() => undefined);
      return ready ? [{ id, name: provider.name }] : [];
    }),
  );
  return found.flat();
}
