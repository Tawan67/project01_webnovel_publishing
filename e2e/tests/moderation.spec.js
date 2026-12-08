import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_013: what a banned reader sees. The admin acts through the API here (the dashboard UI is in admin.spec.js).
test("TC-013-21 reader banned from a novel, then site-wide", async ({ page, browser, baseURL }) => {
  const writer = await browser.newContext();
  await signIn(writer, baseURL, { role: "WRITER", name: "E2E Writer" });
  const writerApi = await api(writer, baseURL);
  const novel = await writerApi.createNovel();
  const chapter = await writerApi.addChapter(novel.id, "Chapter 1 — Banned");
  await writer.close();

  await signIn(page.context(), baseURL, { role: "READER", name: "E2E Reader" });
  const reader = await (await api(page.context(), baseURL)).me();
  const admin = await browser.newContext();
  await signIn(admin, baseURL, { admin: true, name: "E2E Admin" });
  const adminApi = await api(admin, baseURL);

  // Per-novel ban for 7 days: the chapter shows the ban end instead of the content.
  await page.goto(`/chapters/${chapter.id}`);
  await expect(page.getByRole("heading", { level: 1, name: "Chapter 1 — Banned" })).toBeVisible();
  await adminApi.ban({ user_id: reader.id, scope: "NOVEL", novel_id: novel.id, reason: "E2E", duration_days: 7 });
  await page.reload();
  await expect(page.getByRole("heading", { name: "You cannot open this novel" })).toBeVisible();
  await expect(page.getByText(/You are banned from this novel until \d{1,2} \w{3} \d{4}, \d{2}:\d{2}\./)).toBeVisible();

  // Site-wide permanent ban: the next page load signs the reader out and shows /banned.
  await adminApi.ban({ user_id: reader.id, scope: "SITE", novel_id: null, reason: "E2E", duration_days: null });
  await page.goto("/");
  await expect(page).toHaveURL("/banned?until=permanent");
  await expect(page.getByText("This account is banned permanently.", { exact: false })).toBeVisible();
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await admin.close();
});
