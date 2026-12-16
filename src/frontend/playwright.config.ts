import { defineConfig, devices } from "@playwright/test";

// Run `npm run build` first: the tests are about what ships, not the development server.
export default defineConfig({
  testDir: "e2e",
  forbidOnly: !!process.env.CI,
  workers: 1,
  use: { baseURL: "http://127.0.0.1:3199" },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  webServer: [
    { command: "node e2e/fake-api.mjs", port: 8799 },
    {
      command: "node e2e/serve.mjs",
      port: 3199,
      env: { PORT: "3199", EIDOS_API_URL: "http://127.0.0.1:8799" },
    },
  ],
});
