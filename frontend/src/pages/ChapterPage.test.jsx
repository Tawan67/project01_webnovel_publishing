import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { chapterDetail, comment, novelDetail } from "../test/fixtures.js";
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

    const toolbar = await screen.findByRole("navigation", { name: "Reader toolbar" });
    expect(within(toolbar).getByRole("link", { name: "Previous chapter" })).toHaveAttribute("href", "/chapters/300");
    fireEvent.click(within(toolbar).getByRole("link", { name: "Next chapter" }));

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

  it("TC-006-06 the reader toolbar has Previous, Contents and Next; Novel info is in the site header", async () => {
    mockApi({ ...GUEST, ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail() } });
    renderPage("/chapters/301");

    const toolbar = await screen.findByRole("navigation", { name: "Reader toolbar" });
    expect(within(toolbar).getAllByRole("link").map((link) => link.getAttribute("aria-label"))).toEqual(["Previous chapter", "Next chapter"]);
    expect(within(toolbar).getByRole("link", { name: "Previous chapter" })).toHaveAttribute("href", "/chapters/300");
    expect(within(toolbar).getByRole("button", { name: "Contents" })).toBeInTheDocument();
    expect(within(toolbar).getByRole("link", { name: "Next chapter" })).toHaveAttribute("href", "/chapters/302");
    // The header gets Novel info one render later (the reader page tells Layout after the chapter loads).
    expect(await within(screen.getByRole("navigation", { name: "Site" })).findByRole("link", { name: "Novel info" })).toHaveAttribute("href", "/novels/12");
  });

  it("TC-006-06 on the first chapter Previous is disabled", async () => {
    mockApi({ ...GUEST, ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail({ previous: null }) } });
    renderPage("/chapters/301");

    const toolbar = await screen.findByRole("navigation", { name: "Reader toolbar" });
    expect(within(toolbar).getAllByRole("link").map((link) => link.getAttribute("aria-label"))).toEqual(["Next chapter"]);
  });

  it("TC-006-06 Novel info leaves the header when the reader page closes", async () => {
    mockApi({
      ...GUEST, ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /novels/12/": { body: novelDetail() },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/chapters/301");
    const info = await within(screen.getByRole("navigation", { name: "Site" })).findByRole("link", { name: "Novel info" });

    fireEvent.click(info);

    expect(await screen.findByRole("heading", { level: 1, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(within(screen.getByRole("navigation", { name: "Site" })).queryByRole("link", { name: "Novel info" })).toBeNull();
  });

  it("TC-006-07 Contents lists every chapter, marks the current one and opens the chosen one", async () => {
    const fetchMock = mockApi({
      ...GUEST, ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /chapters/302/": { body: chapterDetail({ id: 302, title: "Chapter 3", previous: { id: 301, title: "Chapter 2" }, next: null }) },
      "GET /novels/12/chapters/": {
        body: [300, 301, 302].map((id, i) => ({ id, position: i + 1, title: `Chapter ${i + 1}`, status: "PUBLISHED", published_at: "2026-12-07T13:00:00Z" })),
      },
    });
    renderPage("/chapters/301");

    fireEvent.click(await screen.findByRole("button", { name: "Contents" }));

    const dialog = screen.getByRole("dialog", { name: "Contents" });
    const list = await within(dialog).findByRole("list", { name: "Chapters" });
    expect(within(list).getAllByRole("link").map((link) => link.textContent)).toEqual(["Chapter 1", "Chapter 2", "Chapter 3"]);
    expect(within(list).getByRole("link", { name: "Chapter 2" })).toHaveAttribute("aria-current", "page");
    expect(callsTo(fetchMock, "GET", "/novels/12/chapters/")).toHaveLength(1);

    fireEvent.click(within(list).getByRole("link", { name: "Chapter 3" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Chapter 3" })).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("TC-006-07 Close closes the Contents pop-up", async () => {
    mockApi({ ...GUEST, ...NO_COMMENTS, "GET /chapters/301/": { body: chapterDetail() }, "GET /novels/12/chapters/": { body: [] } });
    renderPage("/chapters/301");
    fireEvent.click(await screen.findByRole("button", { name: "Contents" }));
    const dialog = screen.getByRole("dialog", { name: "Contents" });

    fireEvent.click(within(dialog).getByRole("button", { name: "Close" }));

    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("ChapterPage Contents read mark (TC-007-08)", () => {
  it("TC-007-08 Contents shows ✓ Read on other chapters the viewer opened before (not on the current one)", async () => {
    mockApi({
      ...GUEST, ...NO_COMMENTS,
      "GET /chapters/301/": { body: chapterDetail() },
      "GET /novels/12/chapters/": {
        body: [300, 301, 302].map((id, i) => ({
          id, position: i + 1, title: `Chapter ${i + 1}`, status: "PUBLISHED", published_at: "2026-12-07T13:00:00Z", is_read: id !== 302,
        })),
      },
    });
    renderPage("/chapters/301");

    fireEvent.click(await screen.findByRole("button", { name: "Contents" }));

    const list = await within(screen.getByRole("dialog", { name: "Contents" })).findByRole("list", { name: "Chapters" });
    expect(within(list).getByRole("link", { name: /^Chapter 1.*Read$/ })).toBeInTheDocument();
    expect(within(list).getByRole("link", { name: "Chapter 2" })).toHaveAttribute("aria-current", "page"); // current: no mark
    expect(within(list).getByRole("link", { name: "Chapter 3" })).toBeInTheDocument();
  });
});

describe("ChapterPage comment editing (TC-018-07)", () => {
  const withComments = (results) => ({
    "GET /chapters/301/": { body: chapterDetail() },
    "GET /chapters/301/comments/": { body: { count: results.length, next: null, previous: null, results } },
  });

  it("TC-018-07 Edit on the user's own comment saves the new text in place with (edited)", async () => {
    const fetchMock = mockApi({
      ...signedIn({ id: 9, active_role: "READER" }),
      ...withComments([comment({ can_edit: true, can_delete: true }), comment({ id: 78, body: "Not mine" })]),
      "PATCH /comments/77/": (body) => ({ body: comment({ body: body.body, is_edited: true, can_edit: true, can_delete: true }) }),
    });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    expect(within(list).getAllByRole("button", { name: "Edit comment" })).toHaveLength(1); // only on the user's own
    expect(within(list).queryByText("(edited)")).toBeNull();

    fireEvent.click(within(list).getByRole("button", { name: "Edit comment" }));
    const box = within(list).getByRole("textbox", { name: "Edit your comment" });
    expect(box).toHaveValue("Great chapter!");
    fireEvent.change(box, { target: { value: "Great chapter!!" } });
    fireEvent.click(within(list).getByRole("button", { name: "Save" }));

    // Wait for the edit box to close first: until then the textarea itself holds the new text.
    await waitFor(() => expect(within(list).queryByRole("textbox", { name: "Edit your comment" })).toBeNull());
    expect(within(list).getByText("Great chapter!!")).toBeInTheDocument();
    expect(within(list).getByText("(edited)")).toBeInTheDocument();
    expect(callsTo(fetchMock, "PATCH", "/comments/77/")).toEqual([{ body: "Great chapter!!" }]);
  });

  it("TC-018-07 Cancel restores the comment without calling the API", async () => {
    const fetchMock = mockApi({ ...signedIn({ id: 9 }), ...withComments([comment({ can_edit: true, can_delete: true })]) });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    fireEvent.click(within(list).getByRole("button", { name: "Edit comment" }));
    fireEvent.change(within(list).getByRole("textbox", { name: "Edit your comment" }), { target: { value: "Changed" } });
    fireEvent.click(within(list).getByRole("button", { name: "Cancel" }));

    expect(within(list).getByText("Great chapter!")).toBeInTheDocument();
    expect(within(list).queryByRole("textbox", { name: "Edit your comment" })).toBeNull();
    expect(callsTo(fetchMock, "PATCH", "/comments/77/")).toHaveLength(0);
  });

  it("TC-018-07 shows the API's validation error under the edit box", async () => {
    mockApi({
      ...signedIn({ id: 9 }), ...withComments([comment({ can_edit: true, can_delete: true })]),
      "PATCH /comments/77/": {
        status: 400,
        body: { error: { code: "VALIDATION_ERROR", message: "Invalid.", details: { body: ["Ensure this field has no more than 2000 characters."] } } },
      },
    });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    fireEvent.click(within(list).getByRole("button", { name: "Edit comment" }));
    fireEvent.click(within(list).getByRole("button", { name: "Save" }));

    expect(await within(list).findByText("Ensure this field has no more than 2000 characters.")).toBeInTheDocument();
    expect(within(list).getByRole("textbox", { name: "Edit your comment" })).toHaveAttribute("aria-invalid", "true");
  });

  it("TC-018-07 an edited comment from the API shows (edited)", async () => {
    mockApi({ ...GUEST, ...withComments([comment({ is_edited: true })]) });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    expect(within(list).getByText("(edited)")).toBeInTheDocument();
    expect(within(list).queryByRole("button", { name: "Edit comment" })).toBeNull();
  });
});
