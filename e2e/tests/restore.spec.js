import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_029: deleted novels and chapters can be restored by their writer within 3 days.
test("TC-029-10 writer deletes a chapter and the novel, then restores both", async ({ page, browser, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER", name: "E2E Writer" });
  const writer = await api(page.context(), baseURL);
  const novel = await writer.createNovel();
  await writer.addChapter(novel.id, "Chapter 1 — Stays");
  const doomed = await writer.addChapter(novel.id, "Chapter 2 — Comes back");
  page.on("dialog", (dialog) => dialog.accept());

  // Delete chapter 2, then the whole novel, through the UI.
  await page.goto(`/chapters/${doomed.id}`);
  await page.getByRole("button", { name: "Delete chapter" }).click();
  await expect(page).toHaveURL(`/novels/${novel.id}`);
  await expect(page.getByRole("region", { name: "Deleted chapters" }).getByText("Chapter 2 — Comes back")).toBeVisible();
  await page.getByRole("button", { name: "Delete novel" }).click();
  await expect(page).toHaveURL("/");

  // Restore the novel from the dashboard.
  await page.goto("/dashboard");
  const deletedNovels = page.getByRole("region", { name: "Recently deleted novels" });
  await expect(deletedNovels.getByText(/can be restored until/)).toBeVisible();
  await deletedNovels.getByRole("button", { name: `Restore ${novel.title}` }).click();
  await page.getByRole("link", { name: novel.title, exact: true }).click();

  // Chapter 2 is still deleted (deleted on its own); restore it from the novel page.
  const chapters = page.getByRole("region", { name: "Chapters" });
  await expect(chapters.getByRole("link", { name: "Chapter 1 — Stays" })).toBeVisible();
  await expect(chapters.getByRole("link", { name: "Chapter 2 — Comes back" })).toHaveCount(0);
  await page.getByRole("region", { name: "Deleted chapters" })
    .getByRole("button", { name: "Restore Chapter 2 — Comes back" }).click();
  await expect(chapters.getByRole("link", { name: "Chapter 2 — Comes back" })).toBeVisible();

  // A guest can read both again.
  const guest = await browser.newContext();
  const guestPage = await guest.newPage();
  await guestPage.goto(`/chapters/${doomed.id}`);
  await expect(guestPage.getByRole("heading", { level: 1, name: "Chapter 2 — Comes back" })).toBeVisible();
  await guest.close();
});
