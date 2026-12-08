import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { chapterDetail, comment } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const NO_COMMENTS = {
  "GET /chapters/301/comments/": { body: { count: 0, next: null, previous: null, results: [] } },
  "GET /chapters/302/comments/": { body: { count: 0, next: null, previous: null, results: [] } },
};

describe("ChapterPage", () => {
  it("TC-001-02 a guest reads the chapter content", async () => {
    mockApi({ ...GUEST, ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail() } });
    renderPage("/chapters/301");

    expect(await screen.findByRole("heading", { level: 1, name: "Chapter 2" })).toBeInTheDocument();
    expect(screen.getByText("The hall was silent.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Dark Magic Academy" })).toHaveAttribute("href", "/novels/12");
    expect(screen.getByText("7 Dec 2026, 20:00")).toBeInTheDocument();
  });

  it("TC-006-05 next / previous navigate to the right chapter", async () => {
    mockApi({
      ...GUEST, ...NO_COMMENTS,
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
    mockApi({ ...GUEST, ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail({ previous: null }) } });
    renderPage("/chapters/301");

    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryAllByRole("link", { name: /previous chapter/i })).toEqual([]);
  });

  it("owner in Writer role sees Edit / Delete", async () => {
    mockApi({ ...signedIn(), ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail({ is_owner: true }) } });
    renderPage("/chapters/301");

    expect(await screen.findByRole("link", { name: "Edit chapter" })).toHaveAttribute("href", "/chapters/301/edit");
    expect(screen.getByRole("button", { name: "Delete chapter" })).toBeInTheDocument();
  });

  it("TC-012-11 a guest reads comments as plain text and gets a sign-in link", async () => {
    mockApi({
      ...GUEST,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /chapters/301/comments/": {
        body: { count: 2, next: null, previous: null, results: [
          comment({ id: 1, body: "<b>bold?</b>" }),
          comment({ id: 2, body: null, is_deleted: true }),
        ] },
      },
    });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    expect(within(list).getByText("<b>bold?</b>")).toBeInTheDocument();
    expect(within(list).getByText("Comment deleted")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Comments (2)" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in to comment" })).toHaveAttribute("href", "/signin?next=%2Fchapters%2F301");
    expect(screen.queryByRole("textbox", { name: "Your comment" })).toBeNull();
  });

  it("TC-012-11 a signed-in reader posts a comment and deletes it", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const fetchMock = mockApi({
      ...signedIn({ active_role: "READER" }), ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "POST /chapters/301/comments/": (body) => ({ status: 201, body: comment({ id: 9, body: body.body, can_edit: true, can_delete: true }) }),
      "DELETE /comments/9/": { status: 204 },
    });
    renderPage("/chapters/301");

    fireEvent.change(await screen.findByRole("textbox", { name: "Your comment" }), { target: { value: "Great chapter!" } });
    fireEvent.click(screen.getByRole("button", { name: "Post comment" }));

    const list = await screen.findByRole("list", { name: "Comments" });
    expect(within(list).getByText("Great chapter!")).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/chapters/301/comments/")).toEqual([{ body: "Great chapter!" }]);
    expect(screen.getByRole("textbox", { name: "Your comment" })).toHaveValue("");

    fireEvent.click(within(list).getByRole("button", { name: "Delete comment" }));

    expect(await within(list).findByText("Comment deleted")).toBeInTheDocument();
    expect(within(list).queryByText("Great chapter!")).toBeNull();
  });

  it("TC-012-11 shows the API's validation error under the comment box", async () => {
    mockApi({
      ...signedIn(), ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "POST /chapters/301/comments/": {
        status: 400,
        body: { error: { code: "VALIDATION_ERROR", message: "Invalid.", details: { body: ["Ensure this field has no more than 2000 characters."] } } },
      },
    });
    renderPage("/chapters/301");

    fireEvent.change(await screen.findByRole("textbox", { name: "Your comment" }), { target: { value: "x" } });
    fireEvent.click(screen.getByRole("button", { name: "Post comment" }));

    expect(await screen.findByText("Ensure this field has no more than 2000 characters.")).toBeInTheDocument();
  });

  it("loads more comments page by page", async () => {
    mockApi({
      ...GUEST,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /chapters/301/comments/": {
        body: { count: 2, next: "/api/v1/chapters/301/comments/?page=2", previous: null, results: [comment({ id: 1, body: "first" })] },
      },
      "GET /chapters/301/comments/?page=2": {
        body: { count: 2, next: null, previous: "/api/v1/chapters/301/comments/", results: [comment({ id: 2, body: "second" })] },
      },
    });
    renderPage("/chapters/301");

    fireEvent.click(await screen.findByRole("button", { name: "Load more comments" }));

    expect(await screen.findByText("second")).toBeInTheDocument();
    expect(screen.getByText("first")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Load more comments" })).toBeNull();
  });

  it("TC-013-20 a user banned from the novel sees the ban end date instead of the chapter", async () => {
    mockApi({
      ...signedIn({ active_role: "READER" }),
      "GET /chapters/301/": {
        status: 403,
        body: { error: { code: "NOVEL_BANNED_FOR_USER", message: "You are banned from this novel.", details: { expires_at: "2026-12-14T15:20:00Z" } } },
      },
    });
    renderPage("/chapters/301");

    expect(await screen.findByRole("heading", { name: "You cannot open this novel" })).toBeInTheDocument();
    expect(screen.getByText("You are banned from this novel until 14 Dec 2026, 22:20.")).toBeInTheDocument();
    expect(screen.queryByText("The hall was silent.")).toBeNull();
  });

  it("TC-017-10 an admin deletes the chapter after confirming; the writer is told it cannot be restored", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true);
    const fetchMock = mockApi({
      ...signedIn({ is_admin: true }), ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "DELETE /admin/chapters/301/": { status: 204 },
      "GET /novels/12/": { body: { error: { code: "NOT_FOUND" } }, status: 404 },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/chapters/301");

    const admin = await screen.findByRole("region", { name: "Admin actions" });
    fireEvent.click(within(admin).getByRole("button", { name: "Delete chapter (admin)" }));

    await waitFor(() => expect(callsTo(fetchMock, "DELETE", "/admin/chapters/301/")).toHaveLength(1));
    expect(confirm.mock.calls[0][0]).toMatch(/cannot restore/);
  });
});
