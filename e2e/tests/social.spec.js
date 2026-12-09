import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_012: likes and comments. Each test creates its own novel through the API.
async function novelWithChapter(browser, baseURL) {
  const writer = await browser.newContext();
  await signIn(writer, baseURL, { role: "WRITER", name: "E2E Writer" });
  const calls = await api(writer, baseURL);
  const novel = await calls.createNovel();
  const chapter = await calls.addChapter(novel.id, "Chapter 1 — Likes");
  await writer.close();
  return { novel, chapter };
}

test("TC-012-08 guest clicks Like, signs in (mocked Google) and lands back on the novel", async ({ page, browser, baseURL }) => {
  const { novel } = await novelWithChapter(browser, baseURL);
  // Google is never called in tests: the sign-in URL is answered by signing the browser in
  // (e2e_login) and redirecting to `next`, as the backend callback does after a real sign-in (TC-002).
  await page.route("**/api/v1/auth/google/login/**", async (route) => {
    const next = new URL(route.request().url()).searchParams.get("next");
    await signIn(page.context(), baseURL, { role: "READER", name: "E2E Reader" });
    await route.fulfill({ status: 302, headers: { Location: next } });
  });

  await page.goto(`/novels/${novel.id}`);
  await page.getByRole("link", { name: "Sign in to like" }).click();
  await expect(page).toHaveURL(`/signin?next=%2Fnovels%2F${novel.id}`);
  await page.getByRole("link", { name: "Continue with Google" }).click();

  await expect(page).toHaveURL(`/novels/${novel.id}`);
  await expect(page.getByRole("button", { name: "Like" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Your profile" })).toBeVisible();
});

test("TC-012-12 reader likes a novel, comments on a chapter and deletes the comment", async ({ page, browser, baseURL }) => {
  const { novel, chapter } = await novelWithChapter(browser, baseURL);
  await signIn(page.context(), baseURL, { role: "READER", name: "E2E Reader" });

  await page.goto(`/novels/${novel.id}`);
  await expect(page.getByText("0 likes")).toBeVisible();
  await page.getByRole("button", { name: "Like" }).click();
  await expect(page.getByRole("button", { name: "Liked" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("1 like", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("button", { name: "Liked" })).toBeVisible(); // stored, not just local state

  await page.getByRole("link", { name: "Chapter 1 — Likes" }).click();
  await expect(page).toHaveURL(`/chapters/${chapter.id}`);
  await page.getByLabel("Your comment").fill("Great chapter! <b>not bold</b>");
  await page.getByRole("button", { name: "Post comment" }).click();
  const comments = page.getByRole("list", { name: "Comments" });
  await expect(comments.getByText("Great chapter! <b>not bold</b>")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Comments (1)" })).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await comments.getByRole("button", { name: "Delete comment" }).click();
  await expect(comments.getByText("Comment deleted")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("list", { name: "Comments" }).getByText("Comment deleted")).toBeVisible();
});

test("TC-031-06 a new display name shows on the user's old comment", async ({ page, browser, baseURL }) => {
  const { chapter } = await novelWithChapter(browser, baseURL);
  await signIn(page.context(), baseURL, { role: "READER", name: "Old Name" });
  await page.goto(`/chapters/${chapter.id}`);
  await page.getByLabel("Your comment").fill("First!");
  await page.getByRole("button", { name: "Post comment" }).click();
  const comments = page.getByRole("list", { name: "Comments" });
  await expect(comments.getByText("Old Name")).toBeVisible();

  await page.getByRole("link", { name: "Your profile" }).click();
  await page.getByRole("button", { name: "Edit display name" }).click();
  await page.getByLabel("New display name").fill("  ชื่อใหม่ New  ");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "ชื่อใหม่ New" })).toBeVisible();

  await page.goto(`/chapters/${chapter.id}`);
  await expect(comments.getByText("ชื่อใหม่ New")).toBeVisible();
  await expect(comments.getByText("Old Name")).toHaveCount(0);
});

// req_018: the author edits their comment; the new text and "(edited)" are stored, not just local state.
test("TC-018-08 user edits their comment and sees the new text with (edited) after a reload", async ({ page, browser, baseURL }) => {
  const { chapter } = await novelWithChapter(browser, baseURL);
  await signIn(page.context(), baseURL, { role: "READER", name: "E2E Editor" });
  await page.goto(`/chapters/${chapter.id}`);
  await page.getByLabel("Your comment").fill("Frist!");
  await page.getByRole("button", { name: "Post comment" }).click();
  const comments = page.getByRole("list", { name: "Comments" });
  await expect(comments.getByText("Frist!")).toBeVisible();
  await expect(comments.getByText("(edited)")).toHaveCount(0);

  await comments.getByRole("button", { name: "Edit comment" }).click();
  await comments.getByLabel("Edit your comment").fill("First! (typo fixed)");
  await comments.getByRole("button", { name: "Save" }).click();
  await expect(comments.getByLabel("Edit your comment")).toHaveCount(0);
  await expect(comments.getByText("First! (typo fixed)")).toBeVisible();

  await page.reload();
  await expect(comments.getByText("First! (typo fixed)")).toBeVisible();
  await expect(comments.getByText("(edited)")).toBeVisible();
  await expect(comments.getByText("Frist!")).toHaveCount(0);
});
