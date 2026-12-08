import { expect, test } from "@playwright/test";
import { png } from "../support/files.js";
import { api, signIn } from "../support/session.js";

test("TC-011-06 uploaded cover is shown on Home and on the novel page", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const writer = await api(page.context(), baseURL);
  const novel = await writer.createNovel();
  await writer.addChapter(novel.id, "Chapter 1"); // Home lists novels with a published chapter

  await page.goto(`/novels/${novel.id}/edit`);
  await page.getByLabel("Upload cover").setInputFiles({ name: "cover.png", mimeType: "image/png", buffer: png(900, 900) });
  const current = page.getByAltText("Current cover");
  await expect(current).toHaveAttribute("src", /^\/media\/covers\/\d+-[0-9a-f]+\.webp$/);
  const coverUrl = await current.getAttribute("src");
  expect(await current.evaluate((img) => [img.naturalWidth, img.naturalHeight])).toEqual([600, 900]);

  await page.goto(`/novels/${novel.id}`);
  await expect(page.getByRole("article").locator("img").first()).toHaveAttribute("src", coverUrl);

  await page.goto("/");
  const card = page.getByRole("region", { name: "Recently updated" }).getByRole("article").filter({ hasText: novel.title });
  await expect(card.locator("img")).toHaveAttribute("src", coverUrl);

  // Media files get the locked-down headers from nginx.
  const response = await page.request.get(coverUrl);
  expect(response.headers()["content-type"]).toBe("image/webp");
  expect(response.headers()["x-content-type-options"]).toBe("nosniff");
});
