import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// Phase 1 "done when": sign in → Writer → create a novel → write, preview and publish a chapter → read it as a guest.
test("TC-001-03 writer publishes a chapter that a guest can read (TC-004-05, TC-004-06)", async ({ page, browser, baseURL }) => {
  const guest = await browser.newContext();
  const guestPage = await guest.newPage();
  await signIn(page.context(), baseURL, { role: "READER", name: "Writer Tawan" });

  // Switch to Writer and create a novel through the UI.
  await page.goto("/profile"); // the role switch lives on the Profile page (req_031)
  await page.getByRole("button", { name: "Writer" }).click();
  await page.getByRole("link", { name: "Dashboard" }).click();
  await page.getByRole("link", { name: "Create novel" }).click();
  const title = `Phase One Novel ${Date.now()}`;
  await page.getByLabel("Title", { exact: true }).fill(title);
  await page.getByLabel("Author name").fill("Mira");
  await page.getByRole("button", { name: "Create novel" }).click();
  await expect(page.getByRole("heading", { level: 1, name: title })).toBeVisible();
  const novelUrl = page.url();

  // Write → Upload → preview.
  await page.getByRole("link", { name: "Add chapter" }).click();
  await page.getByLabel("Chapter title").fill("Chapter 1 — The Gate");
  await page.getByLabel("Content").fill("The gate opened.\n\n<script>alert('x')</script> stays text.");
  await page.getByRole("button", { name: "Upload" }).click();
  await expect(page.getByRole("heading", { name: "Preview" })).toBeVisible();
  const previewHtml = await page.getByTestId("chapter-content").innerHTML();

  // TC-004-05: nothing is visible to a guest before Confirm.
  await guestPage.goto(new URL(novelUrl).pathname);
  await expect(guestPage.getByText("No chapters yet.")).toBeVisible();

  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Chapter 1 — The Gate" })).toBeVisible();

  // TC-001-03: the novel is on Home under "Recently updated" and the guest can read the chapter.
  await guestPage.goto("/");
  const recent = guestPage.getByRole("region", { name: "Recently updated" });
  await recent.getByRole("link", { name: title }).click();
  await guestPage.getByRole("link", { name: "Chapter 1 — The Gate" }).click();
  await expect(guestPage.getByRole("heading", { level: 1, name: "Chapter 1 — The Gate" })).toBeVisible();

  // TC-004-06: the reader page renders exactly the HTML the writer previewed.
  expect(await guestPage.getByTestId("chapter-content").innerHTML()).toBe(previewHtml);
  await expect(guestPage.getByTestId("chapter-content")).toContainText("<script>alert('x')</script> stays text.");
  await guest.close();
});

test("TC-006-05 next / previous navigate between chapters", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const writerApi = await api(page.context(), baseURL);
  const novel = await writerApi.createNovel();
  const [, second] = [
    await writerApi.addChapter(novel.id, "Chapter 1"),
    await writerApi.addChapter(novel.id, "Chapter 2"),
    await writerApi.addChapter(novel.id, "Chapter 3"),
  ];

  await page.goto(`/chapters/${second.id}`);
  const nav = page.getByRole("navigation", { name: "Chapter navigation (bottom)" });
  await nav.getByRole("link", { name: /next chapter/i }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Chapter 3" })).toBeVisible();
  await expect(nav.getByRole("link", { name: /next chapter/i })).toHaveCount(0);

  await nav.getByRole("link", { name: /previous chapter/i }).click();
  await nav.getByRole("link", { name: /previous chapter/i }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Chapter 1" })).toBeVisible();
  await expect(nav.getByRole("link", { name: /previous chapter/i })).toHaveCount(0);
});

test("TC-G-03 chapter time is shown in Thai time (UTC+7)", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });
  const writerApi = await api(page.context(), baseURL);
  const chapter = await writerApi.addChapter((await writerApi.createNovel()).id, "Timed chapter");

  await page.goto(`/chapters/${chapter.id}`);

  // published_at is UTC ("…Z"); the page must show the same instant in Asia/Bangkok.
  const expected = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Bangkok", day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).format(new Date(chapter.published_at));
  expect(chapter.published_at).toMatch(/Z$/);
  await expect(page.locator("time")).toHaveText(expected);
});
