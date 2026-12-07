import { expect, test } from "@playwright/test";

// Smoke tests: prove the stack is up and Playwright works.
// Real E2E tests are named after TEST_CASES.md ids, e.g. test("TC-010-05 ...").

test("backend health endpoint responds through nginx", async ({ request }) => {
  const response = await request.get("/api/v1/health/");
  expect(response.ok()).toBeTruthy();
  expect(await response.json()).toEqual({ status: "ok" });
});

test("home page loads", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});
