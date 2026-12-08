import { expect, test } from "@playwright/test";
import { DOCX_TYPE, docx } from "../support/files.js";
import { api, signIn } from "../support/session.js";

// req_004 / req_005: preview actions stay on screen, and leaving the page does not lose unsaved work.
const LONG_TEXT = Array.from({ length: 80 }, (_, i) => `Paragraph ${i + 1} of a very long chapter.`).join("\n\n");

async function expectAllOnScreen(page, buttons) {
  for (const name of buttons) await expect(page.getByRole("button", { name })).toBeInViewport();
}

test("TC-004-10 Confirm and Back to editing stay on screen in a long preview", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const novel = await (await api(page.context(), baseURL)).createNovel();
  await page.goto(`/novels/${novel.id}/chapters/new`);
  await page.getByLabel("Chapter title").fill("Long chapter");
  await page.getByLabel("Content").fill(LONG_TEXT);
  await page.getByRole("button", { name: "Upload" }).click();
  await expect(page.getByRole("heading", { name: "Preview" })).toBeVisible();

  for (const width of [360, 1440]) {
    await page.setViewportSize({ width, height: 700 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await expectAllOnScreen(page, ["Confirm", "Back to editing"]);
    await page.getByText("Paragraph 40 of").scrollIntoViewIfNeeded();
    await expectAllOnScreen(page, ["Confirm", "Back to editing"]);
  }
});

test("TC-005-18 review actions stay on screen in a long chapter; Edit works", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const novel = await (await api(page.context(), baseURL)).createNovel();
  const paragraphs = LONG_TEXT.split("\n\n");
  await page.goto(`/novels/${novel.id}/chapters/upload`);
  await page.getByLabel("Chapter files").setInputFiles([
    { name: "Long.docx", mimeType: DOCX_TYPE, buffer: docx(paragraphs) },
    { name: "Short.docx", mimeType: DOCX_TYPE, buffer: docx(["Short."]) },
  ]);
  await page.getByRole("button", { name: "Upload" }).click();
  await page.getByRole("button", { name: "Review one by one" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Long" })).toBeVisible();

  const actions = ["Looks good — next", "Edit", "Back to list", "Skip — publish all now"];
  for (const width of [360, 1440]) {
    await page.setViewportSize({ width, height: 700 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await expectAllOnScreen(page, actions);
    await page.getByText("Paragraph 40 of").scrollIntoViewIfNeeded();
    await expectAllOnScreen(page, actions);
  }

  await page.getByRole("button", { name: "Edit" }).click();
  await expect(page.getByRole("heading", { name: "Edit chapter 1 of 2" })).toBeVisible();
  await expectAllOnScreen(page, ["Save", "Cancel"]);
});

test("TC-005-22 leaving the upload page and coming back continues the same batch", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const novel = await (await api(page.context(), baseURL)).createNovel();
  await page.goto(`/novels/${novel.id}/chapters/upload`);
  await page.getByLabel("Chapter files").setInputFiles(["B", "A"].map((n) => ({
    name: `Part ${n}.docx`, mimeType: DOCX_TYPE, buffer: docx([`Text of part ${n}.`]),
  })));
  await page.getByRole("button", { name: "Upload" }).click();
  await expect(page.getByRole("heading", { name: "Check 2 chapters" })).toBeVisible();

  // Follow an in-app link away, then open the upload page again in the same tab.
  await page.getByRole("link", { name: "Back to novel" }).click();
  await expect(page.getByRole("heading", { level: 1, name: novel.title })).toBeVisible();
  await page.goto(`/novels/${novel.id}/chapters/upload`);

  await expect(page.getByRole("heading", { name: "Check 2 chapters" })).toBeVisible();
  await expect(page.getByText(/Continuing the upload you started earlier/)).toBeVisible();
  await page.getByRole("button", { name: "Publish all" }).click();
  await expect(page.getByRole("region", { name: "Chapters" }).getByRole("link")).toHaveText(["Part B", "Part A"]);
});
