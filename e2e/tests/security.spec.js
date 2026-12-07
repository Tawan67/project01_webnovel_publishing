import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_028 · OWASP A02: security headers on the SPA served by nginx.

test("TC-028-18 SPA has security headers and renders without CSP violations", async ({ page }) => {
  const violations = [];
  page.on("console", (message) => {
    if (/Content Security Policy|Content-Security-Policy/i.test(message.text())) {
      violations.push(message.text());
    }
  });

  const response = await page.goto("/");
  const headers = response.headers();

  expect(headers["content-security-policy"]).toContain("default-src 'self'");
  expect(headers["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(headers["content-security-policy"]).toContain("object-src 'none'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["referrer-policy"]).toBe("same-origin");
  expect(headers["permissions-policy"]).toContain("camera=()");
  expect(headers["server"] ?? "").not.toMatch(/\d/);

  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  expect(violations).toEqual([]);
});

test("TC-028-18 client-side routes get the same headers", async ({ request }) => {
  const response = await request.get("/novels/12");

  expect(response.status()).toBe(200);
  expect(response.headers()["content-security-policy"]).toContain("default-src 'self'");
});

test("TC-028-18 chapter reader and editor preview render without CSP violations", async ({ page, baseURL }) => {
  const violations = [];
  page.on("console", (message) => {
    if (/Content Security Policy|Content-Security-Policy/i.test(message.text())) violations.push(message.text());
  });
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const writerApi = await api(page.context(), baseURL);
  const novel = await writerApi.createNovel();
  const chapter = await writerApi.addChapter(
    novel.id, "Styled attempt",
    '<h2>Head</h2><p style="color:red" onclick="alert(1)">Body</p><blockquote>Q</blockquote><img src="https://evil.example/x.png">',
  );

  await page.goto(`/chapters/${chapter.id}`);
  await expect(page.getByTestId("chapter-content")).toContainText("Body");
  // The backend stripped style / handlers / external images before the page ever saw them.
  expect(await page.getByTestId("chapter-content").innerHTML()).not.toMatch(/style=|onclick|evil\.example/);

  await page.goto(`/novels/${novel.id}/chapters/new`);
  await page.getByLabel("Chapter title").fill("CSP check");
  await page.getByLabel("Content").fill("One.\n\nTwo.");
  await page.getByRole("button", { name: "Upload" }).click();
  await expect(page.getByRole("heading", { name: "Preview" })).toBeVisible();

  expect(violations).toEqual([]);
});
