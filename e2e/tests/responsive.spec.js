import { expect, test } from "@playwright/test";
import { api, signIn } from "../support/session.js";

// req_030: every page works from a 360 px phone to a desktop without horizontal scrolling.
const VIEWPORTS = [360, 768, 1440];
// Long unbroken text (no spaces) is the usual cause of overflow: titles, URLs, comments.
const LONG = "ข".repeat(60) + "Supercalifragilisticexpialidocious".repeat(4);
const LONG_NAME = LONG.slice(0, 100); // display_name max length

async function expectNoHorizontalScroll(page, label) {
  const { scrollWidth, innerWidth, culprits } = await page.evaluate(() => {
    // The innermost elements that stick out past the right edge, to point at what to fix.
    const wide = [...document.body.querySelectorAll("*")].filter(
      (el) => el.getBoundingClientRect().right > window.innerWidth + 0.5,
    );
    const culprits = wide
      .filter((el) => !wide.some((other) => other !== el && el.contains(other)))
      .slice(0, 5)
      .map((el) => `<${el.tagName.toLowerCase()} class="${el.getAttribute("class") ?? ""}">`);
    return { scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth, culprits };
  });
  expect(scrollWidth, `${label}; too wide: ${culprits.join(", ")}`).toBeLessThanOrEqual(innerWidth);
}

async function checkPages(page, paths) {
  for (const width of VIEWPORTS) {
    await page.setViewportSize({ width, height: 800 });
    for (const path of paths) {
      await page.goto(path);
      await expect(page.getByRole("main")).toBeVisible();
      await page.waitForLoadState("networkidle");
      await expectNoHorizontalScroll(page, `${path} at ${width} px`);
    }
  }
}

test("TC-030-01 public pages have no horizontal scroll at 360, 768 and 1440 px", async ({ page, browser, baseURL }) => {
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: LONG_NAME });
  const writer = await api(writerContext, baseURL);
  const novel = await writer.createNovel({ title: LONG, synopsis: `${LONG} https://example.com/${LONG}` });
  const chapter = await writer.addChapter(novel.id, LONG, `<p>${LONG}</p><p>https://example.com/${LONG}</p>`);
  await writerContext.close();

  await checkPages(page, [
    "/", "/signin", "/banned?until=permanent", "/novels", `/search?q=${encodeURIComponent(LONG.slice(0, 50))}`, `/novels/${novel.id}`, `/chapters/${chapter.id}`,
    `/writers/${novel.writer.id}`,
  ]);
});

test("TC-030-01 writer pages have no horizontal scroll at 360, 768 and 1440 px", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER", name: LONG_NAME });
  const writer = await api(page.context(), baseURL);
  const novel = await writer.createNovel({ title: LONG, synopsis: LONG });
  const chapter = await writer.addChapter(novel.id, LONG, `<p>${LONG}</p>`);
  await page.context().request.post(`/api/v1/chapters/${chapter.id}/comments/`, {
    data: { body: LONG },
    headers: { "X-CSRFToken": (await page.context().cookies(baseURL)).find((c) => c.name === "csrftoken").value, Origin: baseURL, Referer: `${baseURL}/` },
  });
  await page.context().request.put(`/api/v1/novels/${novel.id}/like/`, {
    headers: { "X-CSRFToken": (await page.context().cookies(baseURL)).find((c) => c.name === "csrftoken").value, Origin: baseURL, Referer: `${baseURL}/` },
  });

  await checkPages(page, [
    "/",
    "/dashboard",
    "/profile",
    "/likes",
    `/writers/${novel.writer.id}`,
    "/novels/new",
    `/novels/${novel.id}`,
    `/novels/${novel.id}/edit`,
    `/novels/${novel.id}/chapters/new`,
    `/novels/${novel.id}/chapters/upload`,
    `/chapters/${chapter.id}`,
    `/chapters/${chapter.id}/edit`,
  ]);
});

test("TC-030-01 admin dashboard has no horizontal scroll at 360, 768 and 1440 px", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { admin: true, name: LONG_NAME });

  await checkPages(page, ["/admin", "/admin?tab=users", "/admin?tab=bans", "/admin?tab=banned", "/admin?tab=tags"]);
});

test("TC-030-02 header links and role switch stay inside a 360 px screen", async ({ page, baseURL }) => {
  await signIn(page.context(), baseURL, { role: "WRITER", name: LONG_NAME });
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");

  const header = page.getByRole("banner");
  const controls = header.locator("a:visible, button:visible"); // the header search box is display:none on phones
  await expect(controls.first()).toBeVisible();
  for (const control of await controls.all()) {
    const box = await control.boundingBox();
    expect(box, await control.textContent()).not.toBeNull();
    expect(box.x, await control.textContent()).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width, await control.textContent()).toBeLessThanOrEqual(360);
  }
  await expectNoHorizontalScroll(page, "header at 360 px");
});

test("TC-030-03 the Report dialog fits a 360 px screen", async ({ page, browser, baseURL }) => {
  const writerContext = await browser.newContext({ baseURL });
  await signIn(writerContext, baseURL, { role: "WRITER", name: LONG_NAME });
  const writer = await api(writerContext, baseURL);
  const novel = await writer.createNovel({ title: LONG });
  const chapter = await writer.addChapter(novel.id, LONG);
  await writerContext.close();
  await signIn(page.context(), baseURL, { role: "READER", name: LONG_NAME });
  await page.setViewportSize({ width: 360, height: 800 });

  await page.goto(`/chapters/${chapter.id}`);
  await page.getByRole("button", { name: "Report chapter" }).click();
  const dialog = page.getByRole("dialog", { name: "Report this chapter" });
  await dialog.getByLabel("Why are you reporting it?").fill(LONG);

  for (const control of [dialog, dialog.getByRole("button", { name: "Send report" }), dialog.getByRole("button", { name: "Cancel" })]) {
    const box = await control.boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(360);
  }
  await expectNoHorizontalScroll(page, "Report dialog at 360 px");
});
