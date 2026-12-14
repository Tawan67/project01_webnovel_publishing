import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_024: a reader reports content; an admin reviews it, bans and unbans it (Banned tab), resolves the report.

test("TC-024-16 reader reports a chapter; admin bans it, unbans it and resolves the report", async ({ page, browser, baseURL }) => {
  const title = `E2E reported ${randomUUID().slice(0, 6)}`;
  const writer = await browser.newContext();
  await signIn(writer, baseURL, { role: "WRITER", name: "E2E Writer" });
  const writerApi = await api(writer, baseURL);
  const novel = await writerApi.createNovel();
  const chapter = await writerApi.addChapter(novel.id, title);
  await writer.close();

  // Reader sends the report from the chapter page.
  const reader = await browser.newContext();
  await signIn(reader, baseURL, { role: "READER", name: "E2E Reporter" });
  const readerPage = await reader.newPage();
  await readerPage.goto(`/chapters/${chapter.id}`);
  await readerPage.getByRole("button", { name: "Report chapter" }).click();
  const dialog = readerPage.getByRole("dialog", { name: "Report this chapter" });
  await dialog.getByLabel("Why are you reporting it?").fill("E2E: copied from another site");
  await dialog.getByRole("button", { name: "Send report" }).click();
  await expect(readerPage.getByRole("status")).toHaveText("Report sent");

  // Admin finds it in the Reports tab (the default one) and bans the chapter from the row.
  await signIn(page.context(), baseURL, { admin: true, name: "E2E Admin" });
  page.on("dialog", (d) => d.accept());
  await page.goto("/admin");
  const row = () => page.getByRole("list", { name: "Reports" }).getByRole("listitem").filter({ hasText: title });
  await expect(row()).toContainText("E2E: copied from another site");
  await expect(row()).toContainText("By E2E Reporter");
  await row().getByRole("button", { name: "Ban chapter" }).click();
  await expect(row()).toContainText("BANNED");

  await readerPage.reload();
  await expect(readerPage.getByRole("heading", { level: 1, name: "Not found" })).toBeVisible();

  // Unban from the Banned tab.
  await page.getByRole("tab", { name: "Banned" }).click();
  await page.getByRole("button", { name: "Chapters" }).click();
  await page.getByRole("button", { name: `Unban ${title}` }).click();
  await expect(page.getByRole("button", { name: `Unban ${title}` })).toHaveCount(0);

  await readerPage.reload();
  await expect(readerPage.getByRole("heading", { level: 1, name: title })).toBeVisible();
  await reader.close();

  // Resolve the report: it leaves the Open queue.
  await page.getByRole("tab", { name: "Reports" }).click();
  await expect(row()).toContainText("ACTIVE");
  await row().getByRole("button", { name: "Resolve" }).click();
  await expect(row()).toHaveCount(0);
});
