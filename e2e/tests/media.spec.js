import { expect, test } from "@playwright/test";
import { DOCX_TYPE, docx, png } from "../support/files.js";
import { api, signIn } from "../support/session.js";

// Phase 2 "done when": a writer uploads 10 .docx files, reorders them, edits one in the preview,
// presses Skip, and all 10 chapters appear with the correct titles and order.
test("TC-005-17 writer uploads 10 .docx files, reorders, edits one, Skips and all 10 are published", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const novel = await (await api(page.context(), baseURL)).createNovel();
  const uploadOrder = [7, 10, 1, 4, 2, 9, 3, 6, 8, 5];
  const files = uploadOrder.map((n) => ({
    name: `Chapter ${n}.docx`, mimeType: DOCX_TYPE, buffer: docx([`Chapter ${n} opening.`, `ตอนที่ ${n} ภาษาไทย`]),
  }));

  // Start from the writer dashboard (req_017).
  await page.goto("/dashboard");
  await page.getByRole("link", { name: `Upload files to ${novel.title}` }).click();
  await page.getByLabel("Chapter files").setInputFiles(files);
  await page.getByRole("button", { name: "Upload" }).click();
  await expect(page.getByRole("heading", { name: "Check 10 chapters" })).toBeVisible();
  const list = page.getByRole("list", { name: "Chapters to publish" });
  await expect(list.getByRole("listitem").first()).toContainText("Chapter 7");

  // Reorder: alphabetical (natural sort: 2 before 10), then move Chapter 10 to the top by hand.
  await page.getByLabel("Order").selectOption("ALPHABETICAL");
  await expect(list.getByRole("listitem").last()).toContainText("Chapter 10");
  for (let i = 0; i < 9; i++) await page.getByRole("button", { name: "Move Chapter 10 up" }).click();
  await expect(page.getByRole("button", { name: "Move Chapter 10 up" })).toBeDisabled();
  await expect(page.getByLabel("Order")).toHaveValue("MANUAL");

  // Review the first chapter, edit it, then Skip the rest.
  await page.getByRole("button", { name: "Review one by one" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Chapter 10" })).toBeVisible();
  await page.getByRole("button", { name: "Edit" }).click();
  await page.getByLabel("Chapter title").fill("Chapter 10 — Prologue");
  await page.getByLabel("Content").fill("Edited in the preview.");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByTestId("chapter-content")).toHaveText("Edited in the preview.");
  await page.getByRole("button", { name: "Skip — publish all now" }).click();

  // All 10 chapters are public, in the shown order, with the right titles and the edit.
  await expect(page.getByRole("heading", { level: 1, name: novel.title })).toBeVisible();
  const expected = ["Chapter 10 — Prologue", ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => `Chapter ${n}`)];
  await expect(page.getByRole("region", { name: "Chapters" }).getByRole("link")).toHaveText(expected);
  await page.getByRole("link", { name: "Chapter 10 — Prologue" }).click();
  await expect(page.getByTestId("chapter-content")).toHaveText("Edited in the preview.");
  await page.getByRole("link", { name: /next chapter/i }).first().click();
  await expect(page.getByTestId("chapter-content")).toContainText("ตอนที่ 1 ภาษาไทย");
});

test("TC-004-07 image inserted in the editor appears at that spot in preview and on the reader page", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const novel = await (await api(page.context(), baseURL)).createNovel();

  await page.goto(`/novels/${novel.id}/chapters/new`);
  await page.getByLabel("Chapter title").fill("Chapter with a map");
  const content = page.getByLabel("Content");
  await content.fill("Before the map.\n\nAfter the map.");
  await content.evaluate((el) => el.setSelectionRange(15, 15));
  await page.getByLabel("Insert image").setInputFiles({ name: "map.png", mimeType: "image/png", buffer: png(400, 300) });
  await expect(content).toHaveValue(/^Before the map\.\n\n\[image: \/media\/chapters\/[0-9a-f]+\.webp\]\n\nAfter the map\.$/);

  await page.getByRole("button", { name: "Upload" }).click();
  const order = (root) => root.evaluate((el) => [...el.children].map((child) => child.tagName));
  await expect(page.getByTestId("chapter-content").locator("img")).toBeVisible();
  expect(await order(page.getByTestId("chapter-content"))).toEqual(["P", "IMG", "P"]);
  await page.getByRole("button", { name: "Confirm" }).click();

  const image = page.getByTestId("chapter-content").locator("img");
  await expect(image).toBeVisible();
  expect(await order(page.getByTestId("chapter-content"))).toEqual(["P", "IMG", "P"]);
  // Served by nginx from the media volume.
  expect(await image.evaluate((img) => img.naturalWidth)).toBe(400);
});

test("TC-010-05 a 3000 px wide chapter image never causes horizontal scrolling", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const writer = await api(page.context(), baseURL);
  const novel = await writer.createNovel();
  const image = await writer.uploadImage(png(3000, 200), "wide.png");
  expect(image.width).toBe(3000);
  const chapter = await writer.addChapter(novel.id, "Wide image", `<p>Look:</p><img src="${image.url}" data-image-id="${image.id}">`);

  for (const width of [360, 768, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    await page.goto(`/chapters/${chapter.id}`);
    const img = page.getByTestId("chapter-content").locator("img");
    await expect(img).toBeVisible();
    await expect.poll(() => img.evaluate((el) => el.complete && el.naturalWidth)).toBe(3000);
    const { scrollWidth, innerWidth } = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    }));
    expect(scrollWidth, `viewport ${width}`).toBeLessThanOrEqual(innerWidth);
  }
});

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
