import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { novelDetail } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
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
    mockApi({
      ...signedIn(), ...CHAPTERS,
      "GET /novels/12/": { body: novelDetail({ is_owner: true }) },
      "GET /novels/12/chapters/?include=deleted": { body: [] },
    });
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

  it("TC-012-11 a guest gets a sign-in link that comes back to the novel", async () => {
    mockApi({ ...GUEST, ...CHAPTERS, "GET /novels/12/": { body: novelDetail({ total_likes: 843 }) } });
    renderPage("/novels/12");

    const link = await screen.findByRole("link", { name: "Sign in to like" });
    expect(link).toHaveAttribute("href", "/signin?next=%2Fnovels%2F12");
    expect(screen.getByText("843 likes")).toBeInTheDocument();
  });

  it("TC-012-11 a signed-in reader likes and unlikes the novel", async () => {
    const fetchMock = mockApi({
      ...signedIn({ active_role: "READER" }), ...CHAPTERS,
      "GET /novels/12/": { body: novelDetail({ is_liked: false, total_likes: 0 }) },
      "PUT /novels/12/like/": { body: { is_liked: true, total_likes: 1 } },
      "DELETE /novels/12/like/": { body: { is_liked: false, total_likes: 0 } },
    });
    renderPage("/novels/12");

    fireEvent.click(await screen.findByRole("button", { name: "Like" }));

    const liked = await screen.findByRole("button", { name: "Liked" });
    expect(liked).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("1 like")).toBeInTheDocument();

    fireEvent.click(liked);

    expect(await screen.findByRole("button", { name: "Like" })).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByText("0 likes")).toBeInTheDocument();
    expect(callsTo(fetchMock, "PUT", "/novels/12/like/")).toHaveLength(1);
    expect(callsTo(fetchMock, "DELETE", "/novels/12/like/")).toHaveLength(1);
  });

  it("TC-013-20 a permanent per-novel ban is shown on the novel page", async () => {
    const banned = {
      status: 403,
      body: { error: { code: "NOVEL_BANNED_FOR_USER", message: "You are banned from this novel.", details: { expires_at: null } } },
    };
    mockApi({ ...signedIn(), "GET /novels/12/": banned, "GET /novels/12/chapters/": banned });
    renderPage("/novels/12");

    expect(await screen.findByText("You are banned from this novel permanently.")).toBeInTheDocument();
  });

  it("TC-029-09 the owner sees deleted chapters with the deadline and restores one", async () => {
    let restored = false;
    const chapter3 = { id: 302, position: 3, title: "Chapter 3", status: "PUBLISHED", publish_at: null, published_at: "2026-12-08T13:00:00Z" };
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /novels/12/": { body: novelDetail({ is_owner: true }) },
      "GET /novels/12/chapters/": () => ({ body: restored ? [chapter3] : [] }),
      "GET /novels/12/chapters/?include=deleted": () => ({
        body: restored ? [] : [{ ...chapter3, deleted_at: "2026-12-08T03:00:00Z", restore_until: "2026-12-11T03:00:00Z" }],
      }),
      "POST /chapters/302/restore/": () => {
        restored = true;
        return { body: chapter3 };
      },
    });
    renderPage("/novels/12");

    const section = await screen.findByRole("region", { name: "Deleted chapters" });
    expect(within(section).getByText(/can be restored until 11 Dec 2026, 10:00/)).toBeInTheDocument();
    fireEvent.click(within(section).getByRole("button", { name: "Restore Chapter 3" }));

    expect(await screen.findByRole("link", { name: "Chapter 3" })).toHaveAttribute("href", "/chapters/302");
    expect(screen.queryByRole("region", { name: "Deleted chapters" })).toBeNull();
    expect(callsTo(fetchMock, "POST", "/chapters/302/restore/")).toHaveLength(1);
  });

  it("TC-029-09 the delete confirmation mentions the 3-day restore", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    mockApi({
      ...signedIn(), ...CHAPTERS,
      "GET /novels/12/": { body: novelDetail({ is_owner: true }) },
      "GET /novels/12/chapters/?include=deleted": { body: [] },
    });
    renderPage("/novels/12");

    fireEvent.click(await screen.findByRole("button", { name: "Delete novel" }));

    expect(confirm.mock.calls[0][0]).toMatch(/restore it from your dashboard within 3 days/);
  });

  it("does not ask for deleted chapters when the viewer is not the owner", async () => {
    const fetchMock = mockApi({ ...signedIn(), ...CHAPTERS, "GET /novels/12/": { body: novelDetail({ is_owner: false }) } });
    renderPage("/novels/12");

    await screen.findByRole("heading", { level: 1 });
    expect(callsTo(fetchMock, "GET", "/novels/12/chapters/?include=deleted")).toHaveLength(0);
  });

  it("TC-017-10 an admin bans the novel from its page", async () => {
    vi.spyOn(window, "prompt").mockReturnValue("Plagiarism");
    const fetchMock = mockApi({
      ...signedIn({ is_admin: true, active_role: "READER" }), ...CHAPTERS,
      "GET /novels/12/": { body: novelDetail() },
      "POST /admin/novels/12/ban/": { body: { id: 12, state: "BANNED" } },
      "GET /home/": { body: { recently_updated: [], recommended: { most_liked: [], most_read: [] }, liked_recently_updated: [] } },
    });
    renderPage("/novels/12");

    const admin = await screen.findByRole("region", { name: "Admin actions" });
    fireEvent.click(within(admin).getByRole("button", { name: "Ban novel" }));

    expect(await screen.findByRole("heading", { name: "Recently updated" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/admin/novels/12/ban/")).toEqual([{ reason: "Plagiarism" }]);
  });

  it("shows no admin actions to non-admins", async () => {
    mockApi({ ...signedIn(), ...CHAPTERS, "GET /novels/12/": { body: novelDetail() } });
    renderPage("/novels/12");

    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryByRole("region", { name: "Admin actions" })).toBeNull();
  });
});

describe("NovelPage read mark (TC-007-08)", () => {
  it("TC-007-08 chapters the viewer opened before show ✓ Read; the others do not", async () => {
    mockApi({
      ...GUEST,
      "GET /novels/12/": { body: novelDetail() },
      "GET /novels/12/chapters/": {
        body: [
          { id: 300, position: 1, title: "Chapter 1", status: "PUBLISHED", publish_at: null, published_at: "2026-12-07T13:00:00Z", is_read: true },
          { id: 301, position: 2, title: "Chapter 2", status: "PUBLISHED", publish_at: null, published_at: "2026-12-08T13:00:00Z", is_read: false },
        ],
      },
    });
    renderPage("/novels/12");

    const rows = within(await screen.findByRole("region", { name: "Chapters" })).getAllByRole("listitem");
    expect(rows).toHaveLength(2);
    expect(within(rows[0]).getByText("Read")).toBeInTheDocument();
    expect(within(rows[1]).queryByText("Read")).toBeNull();
  });
});
