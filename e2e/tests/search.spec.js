import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// A tag chip is a <label> around a visually hidden checkbox: click the chip, as a user does.
const chip = (page, name) => page.locator("label").filter({ has: page.getByRole("checkbox", { name, exact: true }) });

// req_015: a Thai title has no spaces, yet searching part of it (with a tag) finds the novel first.
test("TC-015-12 reader searches part of a Thai title with a tag and gets the novel first", async ({ page, browser, baseURL }) => {
  const stamp = String(Date.now()); // one word only this run's novels have
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: "E2E Search Writer" });
  const writer = await api(writerContext, baseURL);
  const tags = await (await writerContext.request.get("/api/v1/tags/")).json();
  const glue = tags.find((tag) => tag.slug === "glue");
  const title = `ระบบเวทมนตร์ไร้ขีดจำกัด ${stamp}`;
  await writer.createNovel({ title, tag_ids: [glue.id] });
  await writer.createNovel({ title: `ระบบเวทมนตร์ ${stamp}` }); // fewer words matched, no tag
  await writerContext.close();

  await page.goto("/novels");
  const header = page.getByRole("navigation", { name: "Site" });
  await header.getByRole("searchbox", { name: "Search titles" }).fill(`เวทมนตร์ไร้ขีดจำกัด ${stamp}`);
  await header.getByRole("button", { name: "Search" }).click();
  await expect(page).toHaveURL(/\/search\?q=/);

  const results = page.getByRole("region", { name: "Results" });
  await expect(results.getByRole("heading", { level: 2 }).first()).toHaveText(title);
  await expect(results.getByRole("heading", { level: 2, name: `ระบบเวทมนตร์ ${stamp}` })).toBeVisible();

  await chip(page, "glue").click();
  await expect(page).toHaveURL(/tags=glue/);
  await expect(results.getByRole("heading", { level: 2 }).first()).toHaveText(title);
  await expect(results.getByRole("heading", { level: 2, name: `ระบบเวทมนตร์ ${stamp}` })).toHaveCount(0);
});
