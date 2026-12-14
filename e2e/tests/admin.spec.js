import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_017: the admin dashboard at /admin (reports, users, bans, banned content, tags); Ban / Delete also on the novel page.

test("TC-017-07 a non-admin cannot open the admin dashboard", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER" });

  await page.goto("/admin");

  await expect(page.getByRole("heading", { name: "Not allowed" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Admin" })).toHaveCount(0);
});

test("TC-017-05 admin finds a user, copies the email, bans and lifts the ban", async ({ page, browser, baseURL }) => {
  const reader = await browser.newContext();
  const { email } = await signIn(reader, baseURL, { role: "READER", name: "E2E Target" });
  await reader.close();
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await signIn(page.context(), baseURL, { admin: true, name: "E2E Admin" });
  page.on("dialog", (dialog) => dialog.accept());

  await page.goto("/");
  await page.getByRole("link", { name: "Admin" }).click();
  await page.getByRole("tab", { name: "Users" }).click();
  const search = page.getByRole("search", { name: "Search users" });
  await search.getByLabel("Email or name").fill(email);
  await search.getByRole("button", { name: "Search" }).click();
  const row = page.getByRole("listitem", { name: email });

  // Copy the email.
  await row.getByRole("button", { name: `Copy email ${email}` }).click();
  await expect(row.getByText("Copied")).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(email);

  // Ban site-wide for 7 days.
  await row.getByRole("button", { name: `Ban ${email}` }).click();
  await row.getByLabel("Reason").fill("E2E spam");
  await row.getByRole("button", { name: "Ban user" }).click();
  await expect(row.getByText(/Banned until \d{1,2} \w{3} \d{4}, \d{2}:\d{2}/)).toBeVisible();

  // Lift it from the Bans tab.
  await page.getByRole("tab", { name: "Bans" }).click();
  await page.getByRole("button", { name: `Lift ban on ${email}` }).click();
  await expect(page.getByRole("listitem", { name: `Ban on ${email}` })).toHaveCount(0);
});

test("TC-020-02 admin adds and deletes a tag", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { admin: true, name: "E2E Admin" });
  page.on("dialog", (dialog) => dialog.accept());
  const name = `e2e-${randomUUID().slice(0, 6)}`;

  await page.goto("/admin?tab=tags");
  const tags = page.getByRole("list", { name: "Tags" });
  await expect(tags.getByText("romance")).toBeVisible();
  await page.getByLabel("New tag").fill(name);
  await page.getByRole("button", { name: "Add tag" }).click();
  await expect(tags.getByText(name)).toBeVisible();

  await page.getByRole("button", { name: `Delete tag ${name}` }).click();
  await expect(tags.getByText(name)).toHaveCount(0);
});

test("TC-013-01 admin bans a novel from its page; guests can no longer open it", async ({ page, browser, baseURL }) => {
  const writer = await browser.newContext();
  await signIn(writer, baseURL, { role: "WRITER", name: "E2E Writer" });
  const novel = await (await api(writer, baseURL)).createNovel();
  await writer.close();
  await signIn(page.context(), baseURL, { admin: true, name: "E2E Admin" });
  page.on("dialog", (dialog) => dialog.accept("E2E plagiarism"));

  await page.goto(`/novels/${novel.id}`);
  await page.getByRole("region", { name: "Admin actions" }).getByRole("button", { name: "Ban novel" }).click();
  await expect(page).toHaveURL("/");

  const guest = await browser.newContext();
  const guestPage = await guest.newPage();
  await guestPage.goto(`/novels/${novel.id}`);
  await expect(guestPage.getByRole("heading", { level: 1, name: "Not found" })).toBeVisible();
  await guest.close();
});
