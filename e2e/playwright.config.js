import { defineConfig, devices } from "@playwright/test";

// E2E tests run against the full stack started with `docker compose up` (http://localhost:8080).
// Override with E2E_BASE_URL, e.g. E2E_BASE_URL=http://localhost:5173 for the Vite dev server.
// Sign-in is mocked with the backend's `e2e_login` command (support/session.js), so Docker Compose must be running.
export default defineConfig({
  testDir: "./tests",
  globalTeardown: "./support/globalTeardown.js",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:8080",
    timezoneId: "Asia/Bangkok",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
