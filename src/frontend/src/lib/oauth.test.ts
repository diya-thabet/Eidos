// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { handle } from "./gateway";
import { finish, offered, start } from "./oauth";

const upstream = vi.fn();

beforeEach(() => {
  vi.stubGlobal("fetch", upstream);
  vi.stubEnv("EIDOS_API_URL", "http://api.internal:8000");
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  upstream.mockReset();
});

const STATE = "eidos_oauth_state_github";

/** What the API answers to the start of a sign-in. */
const toProvider = () =>
  new Response(null, {
    status: 302,
    headers: [
      ["location", "https://github.com/login/oauth/authorize?state=abc"],
      ["set-cookie", `${STATE}=abc; HttpOnly; Path=/; SameSite=lax`],
      ["set-cookie", "something=else; Path=/"],
    ],
  });

const back = (query: string, headers: Record<string, string> = {}) =>
  new Request(`http://web.test/auth/github/callback${query}`, { headers });

const cookies = (response: Response) => response.headers.getSetCookie();

describe("start", () => {
  it("sends the browser to the provider with the state cookie and nothing else", async () => {
    upstream.mockResolvedValue(toProvider());

    const response = await start("github");

    expect(String(upstream.mock.calls[0][0])).toBe("http://api.internal:8000/auth/login");
    expect(upstream.mock.calls[0][1].redirect).toBe("manual");
    expect(response.status).toBe(302);
    expect(response.headers.get("location")).toBe("https://github.com/login/oauth/authorize?state=abc");
    expect(cookies(response)).toEqual([`${STATE}=abc; HttpOnly; Path=/; SameSite=lax`]);
    expect(response.headers.get("cache-control")).toBe("no-store");
  });

  it("asks Google at its own address", async () => {
    upstream.mockResolvedValue(toProvider());

    await start("google");

    expect(String(upstream.mock.calls[0][0])).toBe("http://api.internal:8000/auth/google/login");
  });

  it("knows no other provider", async () => {
    expect((await start("evil")).status).toBe(404);
    expect(upstream).not.toHaveBeenCalled();
  });

  it.each([
    [() => Promise.resolve(new Response("{}", { status: 501 })), "unavailable"],
    [() => Promise.reject(new Error("down")), "unreachable"],
  ])("returns to sign-in when the provider cannot be used", async (answer, error) => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    upstream.mockImplementation(answer);

    expect((await start("github")).headers.get("location")).toBe(`/login?error=${error}`);
  });
});

describe("finish", () => {
  const signedIn = () => Response.json({ access_token: "secret-jwt", user: { name: "A" } });

  it("keeps the token in a cookie and goes to the repositories", async () => {
    upstream.mockResolvedValue(signedIn());
    const headers = { cookie: `eidos_session=old; ${STATE}=abc; other=1`, "x-forwarded-proto": "https" };

    const response = await finish(back("?code=c1&state=abc&extra=x", headers), "github");

    expect(String(upstream.mock.calls[0][0])).toBe("http://api.internal:8000/auth/callback?code=c1&state=abc");
    // the API is shown the state cookie and none of the browser's others
    expect(upstream.mock.calls[0][1].headers).toEqual({ cookie: `${STATE}=abc` });
    expect(response.status).toBe(302);
    expect(response.headers.get("location")).toBe("/");
    expect(await response.text()).toBe("");
    expect(cookies(response)).toEqual([
      "eidos_session=secret-jwt; Path=/; HttpOnly; SameSite=Lax; Secure",
      `${STATE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`,
    ]);
  });

  it("signs nobody in when the API refuses, and does not repeat what it said", async () => {
    upstream.mockResolvedValue(Response.json({ detail: "secret reason" }, { status: 400 }));

    const response = await finish(back("?code=c1&state=forged"), "github");

    expect(response.headers.get("location")).toBe("/login?error=refused");
    expect(cookies(response).join()).not.toContain("eidos_session");
    expect(await response.text()).toBe("");
  });

  it("does not call the API when the person pressed cancel", async () => {
    const response = await finish(back("?error=access_denied&state=abc"), "github");

    expect(response.headers.get("location")).toBe("/login?error=cancelled");
    expect(upstream).not.toHaveBeenCalled();
  });

  it("knows no other provider", async () => {
    expect((await finish(back("?code=c&state=s"), "evil")).status).toBe(404);
  });

  it.each([["auth/callback"], ["auth/google/callback"]])("leaves %s closed to page scripts", async (path) => {
    const response = await handle(new Request(`http://web.test/api/${path}?code=c`), path.split("/"));

    expect(response.status).toBe(404);
    expect(upstream).not.toHaveBeenCalled();
  });
});

describe("offered", () => {
  it("lists the providers the API is set up for", async () => {
    upstream.mockImplementation(async (url: URL) =>
      url.pathname === "/auth/login" ? toProvider() : new Response("{}", { status: 501 }),
    );

    expect(await offered()).toEqual([{ id: "github", name: "GitHub" }]);
  });

  it("offers none when the API cannot be reached", async () => {
    upstream.mockRejectedValue(new Error("down"));

    expect(await offered()).toEqual([]);
  });
});
