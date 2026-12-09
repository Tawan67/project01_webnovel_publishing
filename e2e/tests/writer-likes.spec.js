import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_016 + req_021: a reader likes a novel, finds it under Liked novels, then opens the writer's page from it.
test("TC-021-05 reader likes a novel, sees it in Liked novels and opens the writer page", async ({ page, browser, baseURL }) => {
  const stamp = String(Date.now());
  const writerName = `E2E Writer ${stamp}`;
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: writerName });
  const writer = await api(writerContext, baseURL);
  const liked = await writer.createNovel({ title: `Liked novel ${stamp}` });
  await writer.addChapter(liked.id, "Chapter 1");
  const other = await writer.createNovel({ title: `Other novel ${stamp}` });
  await writerContext.close();

  await signIn(page.context(), baseURL, { name: "E2E Reader" });
  await page.goto(`/novels/${liked.id}`);
  await page.getByRole("button", { name: "Like", exact: true }).click();
  await expect(page.getByRole("button", { name: "Liked", exact: true })).toHaveAttribute("aria-pressed", "true");

  await page.goto("/profile");
  await page.getByRole("link", { name: "Liked novels" }).click();
  await expect(page).toHaveURL(/\/likes$/);
  const results = page.getByRole("region", { name: "Results" });
  await expect(results.getByRole("heading", { level: 2, name: liked.title })).toBeVisible();
  await expect(results.getByRole("heading", { level: 2, name: other.title })).toHaveCount(0);

  await results.getByRole("link", { name: liked.title }).click();
  await page.getByRole("link", { name: writerName }).click();
  await expect(page).toHaveURL(new RegExp(`/writers/${liked.writer.id}$`));
  await expect(page.getByRole("heading", { level: 1, name: writerName })).toBeVisible();
  await expect(page.getByText(/2 novels · 1 like/)).toBeVisible();
  await expect(results.getByRole("heading", { level: 2, name: liked.title })).toBeVisible();
  await expect(results.getByRole("heading", { level: 2, name: other.title })).toBeVisible();
});
