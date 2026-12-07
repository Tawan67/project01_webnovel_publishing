import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelDetail } from "../test/fixtures.js";
import { GUEST, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const CHAPTERS = {
  "GET /novels/12/chapters/": {
    body: [
      { id: 300, position: 1, title: "Chapter 1", status: "PUBLISHED", publish_at: null, published_at: "2026-12-07T13:00:00Z" },
      { id: 301, position: 2, title: "Chapter 2", status: "PUBLISHED", publish_at: null, published_at: "2026-12-08T13:00:00Z" },
    ],
  },
};

describe("NovelPage", () => {
  it("TC-007-06 hides translated-only fields for an ORIGINAL novel", async () => {
    mockApi({ ...GUEST, ...CHAPTERS, "GET /novels/12/": { body: novelDetail({ type: "ORIGINAL" }) } });
    renderPage("/novels/12");

    expect(await screen.findByRole("heading", { level: 1, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(screen.getByText("Original")).toBeInTheDocument();
    expect(screen.queryByText("Original title")).toBeNull();
    expect(screen.queryByText("Translator")).toBeNull();
  });

  it("TC-007-06 shows translated-only fields for a TRANSLATED novel", async () => {
    mockApi({
      ...GUEST, ...CHAPTERS,
      "GET /novels/12/": {
        body: novelDetail({ type: "TRANSLATED", original_title: "暗黒魔法学院", original_language: "Japanese", translator: "Tawan" }),
      },
    });
    renderPage("/novels/12");

    expect(await screen.findByText("暗黒魔法学院")).toBeInTheDocument();
    expect(screen.getByText("Japanese")).toBeInTheDocument();
    expect(screen.getByText("Tawan")).toBeInTheDocument();
  });

  it("lists chapters in order with links and Thai-time dates", async () => {
    mockApi({ ...GUEST, ...CHAPTERS, "GET /novels/12/": { body: novelDetail() } });
    renderPage("/novels/12");

    const first = await screen.findByRole("link", { name: "Chapter 1" });
    expect(first).toHaveAttribute("href", "/chapters/300");
    expect(screen.getByText("7 Dec 2026, 20:00")).toBeInTheDocument();
  });

  it("shows manage buttons only to the owner in the Writer role", async () => {
    mockApi({ ...signedIn(), ...CHAPTERS, "GET /novels/12/": { body: novelDetail({ is_owner: true }) } });
    renderPage("/novels/12");

    expect(await screen.findByRole("link", { name: "Add chapter" })).toHaveAttribute("href", "/novels/12/chapters/new");
    expect(screen.getByRole("button", { name: "Delete novel" })).toBeInTheDocument();
  });

  it("hides manage buttons from other users", async () => {
    mockApi({ ...signedIn(), ...CHAPTERS, "GET /novels/12/": { body: novelDetail({ is_owner: false }) } });
    renderPage("/novels/12");

    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryByRole("link", { name: "Add chapter" })).toBeNull();
  });

  it("shows Not found for a missing / deleted novel", async () => {
    mockApi({
      ...GUEST, ...CHAPTERS,
      "GET /novels/12/": { status: 404, body: { error: { code: "NOT_FOUND", message: "Not found." } } },
    });
    renderPage("/novels/12");

    expect(await screen.findByRole("heading", { name: "Not found" })).toBeInTheDocument();
  });
});
