import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const HOSTILE = "<img src=x onerror=alert(1)><script>alert(2)</script>";

/** Fails the test if anything runs that should not, or if the browser blocks our own code. */
function watch(page: Page): string[] {
  const problems: string[] = [];
  page.on("dialog", (dialog) => {
    problems.push(`dialog: ${dialog.message()}`);
    void dialog.dismiss();
  });
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) problems.push(message.text());
  });
  page.on("pageerror", (error) => problems.push(error.message));
  return problems;
}

async function signIn(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill("e2e@example.com");
  await page.getByLabel("Password").fill("secret123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Repositories" })).toBeVisible();
}

/** Fails on any accessibility violation. */
async function audit(page: Page) {
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
}

async function openReport(page: Page) {
  await signIn(page);
  await page.getByRole("link", { name: /Report for/ }).click();
}

/** Nothing hostile became an element, and nothing ran or was blocked. */
async function expectHarmless(page: Page, problems: string[]) {
  await expect(page.locator("img[src=x]")).toHaveCount(0);
  await expect(page.locator('a[href^="javascript"]')).toHaveCount(0);
  expect(problems).toEqual([]);
}

test("a visitor without a session is sent to sign in", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
});

test("page scripts cannot read the token", async ({ page, context }) => {
  const problems = watch(page);
  await signIn(page);

  const readable = await page.evaluate(() => document.cookie + JSON.stringify(localStorage) + JSON.stringify(sessionStorage));
  expect(readable).not.toContain("e2e-secret-token");
  const [cookie] = await context.cookies();
  expect(cookie).toMatchObject({ name: "eidos_session", httpOnly: true, sameSite: "Lax" });
  expect(problems).toEqual([]);
});

test("hostile repository data is shown as text and runs nothing", async ({ page }) => {
  const problems = watch(page);
  await signIn(page);

  await expect(page.getByRole("heading", { name: HOSTILE })).toBeVisible();
  await expectHarmless(page, problems);
});

test("a hostile report is shown as text and runs nothing", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);

  await expect(page.getByText("71.5")).toBeVisible();
  await expect(page.getByRole("list", { name: "Findings" })).toContainText(HOSTILE);
  await expectHarmless(page, problems);
});

test("a hostile comparison is shown as text and runs nothing", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);
  await page.getByRole("link", { name: "Snapshots" }).click();
  await page.getByRole("button", { name: "Compare" }).click();

  await expect(page.getByRole("list", { name: "Added" })).toContainText(HOSTILE);
  await audit(page);
  await expectHarmless(page, problems);
});

test("going back from a symbol returns to the same filtered list", async ({ page }) => {
  await openReport(page);
  await page.getByRole("link", { name: "Symbols", exact: true }).click();
  await page.getByRole("combobox", { name: "Kind" }).selectOption("method");
  await expect(page).toHaveURL(/kind=method/);

  await page.getByRole("list", { name: "Symbols" }).getByRole("link", { name: "a.b/c" }).click();
  await expect(page.getByRole("region", { name: "Code of a.b/c" })).toBeVisible();
  await page.goBack();

  await expect(page.getByRole("combobox", { name: "Kind" })).toHaveValue("method");
});

test("hostile code and names are shown as text on the file and symbol screens", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);

  await page.getByRole("link", { name: "Files", exact: true }).click();
  await page.getByRole("link", { name: "src/" }).click();
  await page.getByRole("link", { name: "app.py" }).click();
  await expect(page.getByRole("region", { name: "Code of a.b/c" })).toHaveText(HOSTILE);
  await audit(page);

  await page.getByRole("link", { name: "Symbols", exact: true }).click();
  await page.getByRole("link", { name: "a.b/c" }).click();
  await expect(page.getByRole("region", { name: "Code of a.b/c" })).toHaveText(HOSTILE);
  await expect(page.getByRole("list", { name: "Callers" })).toContainText("a.b/c");
  await audit(page);

  await expectHarmless(page, problems);
});

test("an analysis of hostile code is shown as text", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);
  await page.getByRole("link", { name: "Analysis" }).click();

  await expect(page.getByRole("table", { name: "Imports" })).toContainText(HOSTILE);
  await audit(page);
  await expectHarmless(page, problems);
});

test("hostile answers and documents are shown as text", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);

  await page.getByRole("link", { name: "Ask", exact: true }).click();
  await page.getByLabel("Question").fill("what?");
  await page.getByRole("button", { name: "Ask" }).click();
  await expect(page.getByRole("region", { name: "Answer" })).toContainText(HOSTILE);
  await audit(page);

  await page.getByRole("link", { name: "Documents", exact: true }).click();
  await page.getByLabel("Document").selectOption({ label: HOSTILE });
  await expect(page.getByRole("region", { name: HOSTILE })).toHaveText(HOSTILE);
  await audit(page);

  await page.getByRole("link", { name: "Review", exact: true }).click();
  await expect(page.getByLabel("Unified diff")).toBeVisible();
  await audit(page);

  await expectHarmless(page, problems);
});

test("risk, trends and providers are accessible and harmless", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);

  await page.getByRole("link", { name: "Risk", exact: true }).click();
  await expect(page.getByRole("list", { name: "Risk measures" })).toContainText("Cycles: 25 of 100");
  await audit(page);

  await page.getByRole("link", { name: "Trends", exact: true }).click();
  await expect(page.getByRole("img", { name: "Symbols: 5 to 9" })).toBeVisible();
  await audit(page);

  await page.goto("/");
  await page.getByRole("link", { name: "Model providers" }).click();
  await page.getByRole("button", { name: /^Test / }).click();
  await expect(page.getByRole("status")).toContainText(HOSTILE);
  await page.getByLabel(/^Test prompt for /).fill("hello");
  await page.getByRole("button", { name: /^Send to / }).click();
  // the connection test above says the same words in its status line
  await expect(page.locator("p:not([role=status])", { hasText: `Failed: ${HOSTILE}` })).toBeVisible();
  await page.getByRole("button", { name: /^Edit / }).click();
  await audit(page);

  await expectHarmless(page, problems);
});

test("a graph of hostile names is drawn, searched and accessible", async ({ page }) => {
  const problems = watch(page);
  await openReport(page);

  await page.getByRole("link", { name: "Graph", exact: true }).click();
  // the radio itself is hidden from the eye: a reader presses its pill
  await page.locator("label", { hasText: "Types" }).click();
  const drawing = page.getByRole("img", { name: "2 symbols in circles" });
  await expect(drawing).toBeVisible();
  await page.getByRole("searchbox", { name: "Find a symbol" }).fill("onerror");
  await page.getByRole("button", { name: HOSTILE }).click();
  await expect(page.getByRole("region", { name: "Selected symbol" })).toContainText("1 connection");
  await page.getByLabel("Colour by").selectOption("risk");
  await expect(page.getByText(/Grey: no figure/)).toBeVisible();
  await audit(page);

  // a real click lands on a circle: nothing drawn on top of it takes the pointer
  await page.locator('[data-node="a.b/c"]').click();
  await expect(page.getByRole("region", { name: "Selected symbol" })).toContainText("a.b/c");
  await expectHarmless(page, problems);
});

test("the code map is zoomed with the wheel and moved by dragging", async ({ page }) => {
  await openReport(page);
  await page.getByRole("link", { name: "Graph", exact: true }).click();
  const map = page.getByRole("img", { name: /symbols in circles/ });
  await expect(map).toBeVisible();
  const box = async () => (await map.getAttribute("viewBox"))!.split(" ").map(Number);
  const scrolled = () => page.evaluate(() => window.scrollY);
  const before = await box();

  const around = (await map.boundingBox())!;
  await page.mouse.move(around.x + around.width / 2, around.y + around.height / 2);
  await page.mouse.wheel(0, -600);
  await expect.poll(async () => (await box())[2]).toBeLessThan(before[2]);
  expect(await scrolled()).toBe(0);

  const zoomed = await box();
  await page.mouse.down();
  await page.mouse.move(around.x + around.width / 2 + 120, around.y + around.height / 2, { steps: 5 });
  await page.mouse.up();
  await expect.poll(async () => (await box())[0]).toBeLessThan(zoomed[0]);

  await page.getByRole("button", { name: "Show all" }).click();
  await expect.poll(box).toEqual(before);
});

test("signing in with a provider keeps the token from scripts", async ({ page, context }) => {
  const problems = watch(page);
  await page.goto("/login");
  await expect(page.getByRole("link", { name: "Sign in with Google" })).toHaveCount(0);
  await audit(page);

  await page.getByRole("link", { name: "Sign in with GitHub" }).click();

  await expect(page.getByRole("heading", { name: "Repositories" })).toBeVisible();
  expect(await page.evaluate(() => document.cookie)).not.toContain("e2e-secret-token");
  const cookies = await context.cookies();
  expect(cookies.map((cookie) => cookie.name)).toEqual(["eidos_session"]);
  expect(cookies[0]).toMatchObject({ httpOnly: true, sameSite: "Lax" });
  expect(problems).toEqual([]);
});

for (const [query, said] of [
  ["code=good&state=someone-elses", "Sign-in was refused"],
  ["error=access_denied", "Sign-in was cancelled"],
]) {
  test(`a provider answer with ${query} signs nobody in`, async ({ page, context }) => {
    await page.goto(`/auth/github/callback?${query}`);

    await expect(page.getByText(said)).toBeVisible();
    expect(await context.cookies()).toEqual([]);
  });
}

test("the pages carry the Althabet identity", async ({ page, request }) => {
  await page.goto("/login");

  await expect(page.getByRole("link", { name: "Eidos developed by Althabet" })).toBeVisible();
  await expect(page).toHaveTitle("Eidos, developed by Althabet");
  // zitouna green on the main action
  const button = page.getByRole("button", { name: "Sign in" });
  expect(await button.evaluate((el) => getComputedStyle(el).backgroundColor)).toBe("rgb(74, 100, 80)");
  const icon = await page.locator('link[rel="icon"]').getAttribute("href");
  expect(await (await request.get(icon!)).text()).toContain("#4A6450");
});

test("sign out ends the session", async ({ page, context }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  expect(await context.cookies()).toEqual([]);
});

for (const path of ["/", "/login", "/no-such-page"]) {
  test(`security headers on ${path}`, async ({ request }) => {
    const headers = (await request.get(path)).headers();
    expect(headers["content-security-policy"]).toMatch(/script-src 'self' 'nonce-[^']+' 'strict-dynamic';/);
    expect(headers["content-security-policy"]).toContain("frame-ancestors 'none'");
    expect(headers["content-security-policy"]).not.toContain("unsafe-eval");
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["referrer-policy"]).toBe("no-referrer");
    expect(headers["x-powered-by"]).toBeUndefined();
  });
}

test("a change from another site is refused", async ({ request }) => {
  const foreign = await request.post("/api/auth/login", { headers: { origin: "https://evil.example" }, data: {} });
  expect(foreign.status()).toBe(403);
  expect(foreign.headers()["set-cookie"]).toBeUndefined();
});

test("a crafted path does not reach another host", async ({ request }) => {
  const response = await request.get("/api/%2F%2Fevil.example/x", { maxRedirects: 0 });
  expect(await response.json()).toEqual({ detail: "Not authenticated" });
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`no accessibility violations, ${colorScheme}`, async ({ browser }) => {
    const context = await browser.newContext({ colorScheme });
    const page = await context.newPage();
    await page.goto("/login");
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
    await audit(page);
    await signIn(page);
    await expect(page.getByRole("link", { name: /Report for/ })).toBeVisible();
    await audit(page);
    await page.getByRole("link", { name: /Report for/ }).click();
    await expect(page.getByRole("list", { name: "Findings" })).toBeVisible();
    await audit(page);
    await context.close();
  });
}

for (const [system, chosen] of [
  ["light", "dark"],
  ["dark", "light"],
] as const) {
  test(`choosing ${chosen} on a ${system} system repaints and is kept`, async ({ browser }) => {
    const context = await browser.newContext({ colorScheme: system });
    const page = await context.newPage();
    const problems = watch(page);
    await signIn(page);
    const background = () => page.evaluate(() => getComputedStyle(document.documentElement).colorScheme);
    const colour = () => page.locator("p").first().evaluate((el) => getComputedStyle(el).color);
    const before = await colour();

    await page.getByLabel("Theme").selectOption(chosen);
    await page.reload();

    await expect(page.getByLabel("Theme")).toHaveValue(chosen);
    expect(await background()).toBe(chosen);
    await expect.poll(colour).not.toBe(before);
    // the page paints its own background: an embedding window's colour must not show through
    const paper = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    // Althabet graphite and ivory
    expect(paper).toBe(chosen === "dark" ? "rgb(25, 26, 23)" : "rgb(242, 240, 233)");
    await audit(page);
    expect(problems).toEqual([]);
    await context.close();
  });
}
