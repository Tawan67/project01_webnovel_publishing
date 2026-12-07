import { defineConfig, devices } from "@playwright/test";

// E2E tests run against the full stack started with `docker compose up` (http://localhost:8080).
// Override with E2E_BASE_URL, e.g. E2E_BASE_URL=http://localhost:5173 for the Vite dev server.
export default defineConfig({
  testDir: "./tests",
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
