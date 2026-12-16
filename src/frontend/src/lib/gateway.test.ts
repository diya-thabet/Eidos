// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { handle, targetUrl } from "./gateway";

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

function request(path: string, init: RequestInit & { headers?: Record<string, string> } = {}) {
  return new Request(`http://web.test/api/${path}`, {
    ...init,
    headers: { host: "web.test", ...init.headers },
  });
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("targetUrl", () => {
  it.each([
    [["", "evil.example", "x"]],
    [["http:", "", "evil.example"]],
    [["\\\\evil.example"]],
    [["@evil.example"]],
  ])("never leaves the API host for %j", (segments) => {
    expect(targetUrl("http://api.internal:8000", segments, "").host).toBe("api.internal:8000");
  });

  it.each([[["repos", "..", "admin"]], [["."]]])("refuses dot segments %j", (segments) => {
    expect(() => targetUrl("http://api.internal:8000", segments, "")).toThrow();
  });

  it("keeps the path prefix of the API and the query", () => {
    const url = targetUrl("http://host/eidos/", ["repos", "a b"], "?limit=2");
    expect(url.href).toBe("http://host/eidos/repos/a%20b?limit=2");
  });
});

describe("handle", () => {
  it.each([["https://evil.example"], ["null"], [undefined]])(
    "refuses a change from origin %s without calling the API",
    async (origin) => {
      const headers: Record<string, string> = origin ? { origin } : {};
      const response = await handle(request("repos", { method: "POST", headers }), ["repos"]);
      expect(response.status).toBe(403);
      expect(upstream).not.toHaveBeenCalled();
    },
  );

  it("adds the token from the cookie and forwards nothing else of the browser's", async () => {
    upstream.mockResolvedValue(json([]));
    const headers = { cookie: "eidos_session=abc; other=1", authorization: "Bearer forged" };
    await handle(request("repos", { headers }), ["repos"]);

    const sent = new Headers(upstream.mock.calls[0][1].headers);
    expect(sent.get("authorization")).toBe("Bearer abc");
    expect(sent.get("cookie")).toBeNull();
  });

  it.each([["login"], ["signup"]])("keeps the token of %s out of the page", async (step) => {
    upstream.mockResolvedValue(json({ access_token: "secret-jwt", user: { name: "A" } }));
    const init = { method: "POST", headers: { origin: "http://web.test" }, body: "{}" };
    const response = await handle(request(`auth/${step}`, init), ["auth", step]);

    expect(await response.text()).not.toContain("secret-jwt");
    const cookie = response.headers.get("set-cookie");
    expect(cookie).toContain("eidos_session=secret-jwt");
    expect(cookie).toContain("HttpOnly");
    expect(cookie).toContain("SameSite=Lax");
    expect(cookie).toContain("Path=/");
    expect(cookie).not.toContain("Secure");
  });

  it("marks the cookie Secure behind HTTPS", async () => {
    upstream.mockResolvedValue(json({ access_token: "t", user: {} }));
    const headers = { origin: "https://web.test", "x-forwarded-proto": "https" };
    const init = { method: "POST", headers, body: "{}" };
    const response = await handle(request("auth/login", init), ["auth", "login"]);
    expect(response.headers.get("set-cookie")).toContain("Secure");
  });

  it("sets no cookie when the sign-in fails", async () => {
    upstream.mockResolvedValue(json({ detail: "Invalid email or password" }, 401));
    const init = { method: "POST", headers: { origin: "http://web.test" }, body: "{}" };
    const response = await handle(request("auth/login", init), ["auth", "login"]);
    expect(response.status).toBe(401);
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  it("signs out by clearing the cookie", async () => {
    const init = { method: "POST", headers: { origin: "http://web.test" } };
    const response = await handle(request("auth/logout", init), ["auth", "logout"]);
    expect(response.headers.get("set-cookie")).toContain("Max-Age=0");
  });

  it.each([[["auth", "callback"]], [["auth", "google", "callback"]]])(
    "does not expose %j, which answers with the token",
    async (segments) => {
      const response = await handle(request(segments.join("/")), segments);
      expect(response.status).toBe(404);
      expect(upstream).not.toHaveBeenCalled();
    },
  );

  it("drops cookies the API tries to set", async () => {
    upstream.mockResolvedValue(new Response("[]", { headers: { "set-cookie": "x=1" } }));
    const response = await handle(request("repos"), ["repos"]);
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  it("says the API cannot be reached, without internal detail", async () => {
    upstream.mockRejectedValue(new Error("ECONNREFUSED api.internal"));
    const response = await handle(request("repos"), ["repos"]);
    expect(response.status).toBe(502);
    expect(await response.text()).not.toContain("internal");
  });
});
