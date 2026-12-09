import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

test("TC-017-01 sign-in page has only Continue with Google", async ({ page }) => {
  await page.goto("/signin?next=/novels/12");

  const google = page.getByRole("link", { name: "Continue with Google" });
  await expect(google).toHaveAttribute("href", "/api/v1/auth/google/login/?next=%2Fnovels%2F12");
  await expect(page.locator('input[type="password"]')).toHaveCount(0);
  await expect(page.getByRole("textbox")).toHaveCount(0);
});

test("TC-003-08 guests have no role switch and cannot open the Profile page", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("group", { name: "Role" })).toHaveCount(0);

  await page.goto("/profile");
  await expect(page).toHaveURL("/signin?next=%2Fprofile");
});

test("TC-031-07 role switch on the Profile page shows / hides Dashboard without a reload (TC-003-08)", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "READER" });
  await page.goto("/");
  const header = page.getByRole("navigation", { name: "Site" });
  await expect(header.getByRole("group", { name: "Role" })).toHaveCount(0);
  await header.getByRole("link", { name: "Your profile" }).click();
  await expect(page).toHaveURL("/profile");
  await page.evaluate(() => {
    window.__noReload = true;
  });

  const writer = page.getByRole("button", { name: "Writer" });
  await expect(writer).toHaveAttribute("aria-pressed", "false");
  await writer.click();

  await expect(writer).toHaveAttribute("aria-pressed", "true");
  await expect(header.getByRole("link", { name: "Dashboard" })).toBeVisible();
  expect(await page.evaluate(() => window.__noReload)).toBe(true);

  await page.getByRole("button", { name: "Reader" }).click();
  await expect(header.getByRole("link", { name: "Dashboard" })).toHaveCount(0);
});

test("TC-007-06 translated fields only for TRANSLATED (form and page)", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER", name: "Translator Tawan" });

  await page.goto("/novels/new");
  await expect(page.getByLabel("Original title")).toHaveCount(0);
  await page.getByLabel("Type").selectOption("TRANSLATED");
  await expect(page.getByLabel("Original title")).toBeVisible();
  await expect(page.getByLabel("Original language")).toBeVisible();
  await expect(page.getByLabel("Translator")).toBeVisible();
  await page.getByLabel("Type").selectOption("ORIGINAL");
  await expect(page.getByLabel("Original title")).toHaveCount(0);

  const writerApi = await api(page.context(), baseURL);
  const translated = await writerApi.createNovel({
    type: "TRANSLATED", original_title: "暗黒魔法学院", original_language: "Japanese",
  });
  const original = await writerApi.createNovel({ type: "ORIGINAL" });

  await page.goto(`/novels/${translated.id}`);
  await expect(page.getByText("暗黒魔法学院")).toBeVisible();
  await expect(page.getByText("Japanese")).toBeVisible();
  // translator defaults to the writer's name (the Writer field links the same name, so check the Translator field itself)
  await expect(page.getByRole("article").locator('dt:text-is("Translator") + dd')).toHaveText("Translator Tawan");

  await page.goto(`/novels/${original.id}`);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByText("Original title")).toHaveCount(0);
  await expect(page.getByText("Translator", { exact: true })).toHaveCount(0);
});

// req_007: a chapter the reader opened is marked "✓ Read" on the novel page (guests: by the anon_id cookie).
test("TC-007-09 an opened chapter shows ✓ Read on the novel page; the others do not", async ({ page, browser, baseURL }) => {
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: "E2E Read Mark Writer" });
  const writer = await api(writerContext, baseURL);
  const novel = await writer.createNovel();
  await writer.addChapter(novel.id, "Chapter one");
  await writer.addChapter(novel.id, "Chapter two");
  await writerContext.close();

  await page.goto(`/novels/${novel.id}`);
  const chapters = page.getByRole("region", { name: "Chapters" });
  const row = (title) => chapters.getByRole("listitem").filter({ has: page.getByRole("link", { name: title }) });
  await expect(row("Chapter one").getByText("Read", { exact: true })).toHaveCount(0);

  await chapters.getByRole("link", { name: "Chapter one" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Chapter one" })).toBeVisible();
  await page.goto(`/novels/${novel.id}`);

  await expect(row("Chapter one").getByText("Read", { exact: true })).toBeVisible();
  await expect(row("Chapter two").getByText("Read", { exact: true })).toHaveCount(0);
});
