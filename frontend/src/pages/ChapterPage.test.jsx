import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { chapterDetail } from "../test/fixtures.js";
import { GUEST, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

describe("ChapterPage", () => {
  it("TC-001-02 a guest reads the chapter content", async () => {
    mockApi({ ...GUEST, "GET /chapters/301/": { body: chapterDetail() } });
    renderPage("/chapters/301");

    expect(await screen.findByRole("heading", { level: 1, name: "Chapter 2" })).toBeInTheDocument();
    expect(screen.getByText("The hall was silent.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Dark Magic Academy" })).toHaveAttribute("href", "/novels/12");
    expect(screen.getByText("7 Dec 2026, 20:00")).toBeInTheDocument();
  });

  it("TC-006-05 next / previous navigate to the right chapter", async () => {
    mockApi({
      ...GUEST,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /chapters/302/": { body: chapterDetail({ id: 302, title: "Chapter 3", previous: { id: 301, title: "Chapter 2" }, next: null }) },
    });
    renderPage("/chapters/301");

    const top = await screen.findByRole("navigation", { name: "Chapter navigation (top)" });
    expect(top.querySelector('a[rel="prev"]')).toHaveAttribute("href", "/chapters/300");
    fireEvent.click(top.querySelector('a[rel="next"]'));

    expect(await screen.findByRole("heading", { level: 1, name: "Chapter 3" })).toBeInTheDocument();
    expect(screen.queryAllByRole("link", { name: /next chapter/i })).toEqual([]);
  });

  it("first chapter has no previous link", async () => {
    mockApi({ ...GUEST, "GET /chapters/301/": { body: chapterDetail({ previous: null }) } });
    renderPage("/chapters/301");

    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryAllByRole("link", { name: /previous chapter/i })).toEqual([]);
  });

  it("owner in Writer role sees Edit / Delete", async () => {
    mockApi({ ...signedIn(), "GET /chapters/301/": { body: chapterDetail({ is_owner: true }) } });
    renderPage("/chapters/301");

    expect(await screen.findByRole("link", { name: "Edit chapter" })).toHaveAttribute("href", "/chapters/301/edit");
    expect(screen.getByRole("button", { name: "Delete chapter" })).toBeInTheDocument();
  });
});
