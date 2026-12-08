import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_006: the reader toolbar (Previous · Contents · Next) stays on screen; the header hides while scrolling
// down and brings back Novel info on scroll up; Contents pop-up.
const LONG_HTML = Array.from({ length: 80 }, (_, i) => `<p>Paragraph ${i + 1} of a very long chapter.</p>`).join("");

async function novelWithThreeChapters(browser, baseURL) {
  const context = await browser.newContext({ baseURL });
  await signIn(context, baseURL, { role: "WRITER" });
  const writer = await api(context, baseURL);
  const novel = await writer.createNovel();
  const chapters = [];
  for (const title of ["Chapter 1", "Chapter 2", "Chapter 3"]) {
    chapters.push(await writer.addChapter(novel.id, title, title === "Chapter 2" ? LONG_HTML : undefined));
  }
  await context.close();
  return { novel, chapters };
}

test("TC-006-08 toolbar stays on screen; the header hides on scroll down and comes back on scroll up", async ({ page, browser, baseURL }) => {
  const { novel, chapters } = await novelWithThreeChapters(browser, baseURL);
  const toolbar = page.getByRole("navigation", { name: "Reader toolbar" });
  const header = page.getByRole("banner");

  for (const width of [360, 1440]) {
    await page.setViewportSize({ width, height: 700 });
    await page.goto(`/chapters/${chapters[1].id}`);
    await expect(header.getByRole("link", { name: "Novel info" })).toBeInViewport();

    await page.mouse.move(width / 2, 300);
    await page.mouse.wheel(0, 1500);
    await expect(header).not.toBeInViewport();
    for (const name of ["Previous chapter", "Next chapter"]) await expect(toolbar.getByRole("link", { name })).toBeInViewport();
    await expect(toolbar.getByRole("button", { name: "Contents" })).toBeInViewport();

    await page.mouse.wheel(0, -200);
    await expect(header.getByRole("link", { name: "Novel info" })).toBeInViewport();
  }

  await header.getByRole("link", { name: "Novel info" }).click();
  await expect(page.getByRole("heading", { level: 1, name: novel.title })).toBeVisible();
  await expect(header.getByRole("link", { name: "Novel info" })).toHaveCount(0);
});

test("TC-006-09 Contents pop-up opens the chosen chapter; Esc closes it", async ({ page, browser, baseURL }) => {
  const { chapters } = await novelWithThreeChapters(browser, baseURL);
  await page.setViewportSize({ width: 360, height: 700 });
  await page.goto(`/chapters/${chapters[0].id}`);
  const contents = page.getByRole("button", { name: "Contents" });

  await contents.click();
  const dialog = page.getByRole("dialog", { name: "Contents" });
  await expect(dialog.getByRole("link")).toHaveText(["Chapter 1", "Chapter 2", "Chapter 3"]);
  await expect(dialog.getByRole("link", { name: "Chapter 1" })).toHaveAttribute("aria-current", "page");
  await dialog.getByRole("link", { name: "Chapter 3" }).click();

  await expect(page.getByRole("heading", { level: 1, name: "Chapter 3" })).toBeVisible();
  await expect(dialog).toHaveCount(0);

  await contents.click();
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});
