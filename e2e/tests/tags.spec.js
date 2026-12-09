import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// A tag chip is a <label> around a visually hidden checkbox: click the chip, as a user does.
const chip = (page, name) => page.locator("label").filter({ has: page.getByRole("checkbox", { name, exact: true }) });

// req_020: the writer sets tags on the edit page; readers filter by them; a second change waits 7 days.
test("TC-020-17 writer sets tags, a reader finds the novel by them, and the tags are locked", async ({ page, browser, baseURL }) => {
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: "E2E Tag Writer" });
  const writer = await api(writerContext, baseURL);
  const novel = await writer.createNovel();
  await writer.addChapter(novel.id, "Chapter 1 — Tagged"); // newest update: first in the list
  const writerPage = await writerContext.newPage();
  writerPage.on("dialog", (dialog) => dialog.accept());

  await writerPage.goto(`/novels/${novel.id}/edit`);
  await chip(writerPage, "romance").click();
  await chip(writerPage, "glue").click();
  await writerPage.getByRole("button", { name: "Save tags" }).click();
  await expect(writerPage.getByText(/You can change tags again on/)).toBeVisible();

  await page.goto(`/novels/${novel.id}`);
  await page.getByRole("list", { name: "Tags" }).getByRole("link", { name: "glue" }).click();
  await expect(page).toHaveURL("/novels?tags=glue");
  await chip(page, "romance").click();
  await expect(page).toHaveURL("/novels?tags=glue%2Cromance");
  await expect(page.getByRole("heading", { level: 2, name: novel.title })).toBeVisible();

  await writerPage.reload();
  await expect(writerPage.getByText(/You can change tags again on/)).toBeVisible();
  await expect(writerPage.getByRole("checkbox", { name: "drama" })).toBeDisabled();
  await expect(writerPage.getByRole("button", { name: "Save tags" })).toBeDisabled();
  await writerContext.close();
});
