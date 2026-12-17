/** Every screen, in both themes and at phone width: readable by everyone, and nothing off the side. */
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const REPOSITORY = ["", "/files", "/files?path=src%2Fapp.py", "/symbols", "/symbol?name=a.b%2Fc", "/analysis", "/graph"];
const MORE = ["/risk", "/trends", "/ask", "/review", "/docs", "/snapshots"];
const SCREENS = ["/", "/admin/providers", ...[...REPOSITORY, ...MORE].map((part) => `/repos/r1${part}`)];

async function signIn(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill("e2e@example.com");
  await page.getByLabel("Password").fill("secret123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Repositories" })).toBeVisible();
}

async function open(page: Page, path: string) {
  await page.goto(path);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await page.waitForLoadState("networkidle");
}

for (const colorScheme of ["light", "dark"] as const) {
  test(`every screen passes the accessibility check, ${colorScheme}`, async ({ browser }) => {
    test.setTimeout(120_000);
    const context = await browser.newContext({ colorScheme, reducedMotion: "reduce" });
    const page = await context.newPage();
    await signIn(page);
    for (const path of SCREENS) {
      await open(page, path);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map((each) => `${path}: ${each.id}`)).toEqual([]);
    }
    await context.close();
  });
}

test("no screen scrolls sideways on a phone", async ({ browser }) => {
  test.setTimeout(120_000);
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  await signIn(page);
  const wide: string[] = [];
  for (const path of ["/login", ...SCREENS]) {
    await open(page, path);
    const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (over > 0) wide.push(`${path}: ${over}px`);
  }
  expect(wide).toEqual([]);
  await context.close();
});

test("a wrong address gets our own page, with a way back", async ({ page }) => {
  await signIn(page);
  await page.goto("/nothing-here");

  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
  await page.getByRole("link", { name: "Back to your repositories" }).click();
  await expect(page.getByRole("heading", { name: "Repositories" })).toBeVisible();
});

test("the current tab is in sight on a phone", async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  await signIn(page);
  await open(page, "/repos/r1/snapshots");

  const current = page.getByRole("navigation", { name: "Repository" }).locator('[aria-current="page"]');
  await expect(current).toBeInViewport({ ratio: 0.9 });
  await context.close();
});
