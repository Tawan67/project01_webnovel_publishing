import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { chapterDetail, novelDetail } from "../test/fixtures.js";
import { callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const SANITISED = "<p>Hello <strong>world</strong></p>";

function writeChapter() {
  fireEvent.change(screen.getByLabelText("Chapter title"), { target: { value: "Chapter 1" } });
  fireEvent.change(screen.getByLabelText("Content"), { target: { value: "Hello world" } });
  fireEvent.click(screen.getByRole("button", { name: "Upload" }));
}

describe("ChapterEditorPage", () => {
  it("TC-004-05 Upload shows a preview and creates nothing until Confirm", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /chapters/preview/": { body: { title: "Chapter 1", content_html: SANITISED } },
    });
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Chapter title");

    writeChapter();

    expect(await screen.findByRole("heading", { name: "Preview" })).toBeInTheDocument();
    expect(screen.getByTestId("chapter-content").innerHTML).toBe(SANITISED);
    expect(callsTo(fetchMock, "POST", "/chapters/preview/")).toEqual([
      { title: "Chapter 1", content_html: "<p>Hello world</p>" },
    ]);
    expect(callsTo(fetchMock, "POST", "/novels/12/chapters/")).toEqual([]);
  });

  it("TC-004-05 Confirm publishes exactly the previewed HTML and opens the chapter", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /chapters/preview/": { body: { title: "Chapter 1", content_html: SANITISED } },
      "POST /novels/12/chapters/": { status: 201, body: chapterDetail({ id: 400, title: "Chapter 1", content_html: SANITISED, is_owner: true }) },
      "GET /chapters/400/": { body: chapterDetail({ id: 400, title: "Chapter 1", content_html: SANITISED, is_owner: true }) },
    });
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Chapter title");
    writeChapter();

    fireEvent.click(await screen.findByRole("button", { name: "Confirm" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Chapter 1" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/novels/12/chapters/")).toEqual([
      { title: "Chapter 1", content_html: SANITISED, schedule: { mode: "NOW" } },
    ]);
  });

  it("Back to editing keeps what the writer typed", async () => {
    mockApi({ ...signedIn(), "POST /chapters/preview/": { body: { title: "Chapter 1", content_html: "<p>Hello world</p>" } } });
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Chapter title");
    writeChapter();

    fireEvent.click(await screen.findByRole("button", { name: "Back to editing" }));

    expect(screen.getByLabelText("Content")).toHaveValue("Hello world");
  });

  it("shows validation errors from the preview", async () => {
    mockApi({
      ...signedIn(),
      "POST /chapters/preview/": {
        status: 400,
        body: { error: { code: "VALIDATION_ERROR", message: "Invalid input.", details: { title: ["This field may not be blank."] } } },
      },
    });
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Chapter title");

    fireEvent.click(screen.getByRole("button", { name: "Upload" }));

    expect(await screen.findByText("This field may not be blank.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Preview" })).toBeNull();
  });

  it("edits an existing chapter: loads its text, previews, then PATCHes", async () => {
    let stored = chapterDetail({ id: 301, title: "Old", content_html: "<p>Line one</p><p>Line two</p>", is_owner: true });
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /chapters/301/": () => ({ body: stored }),
      "POST /chapters/preview/": (body) => ({ body }),
      "PATCH /chapters/301/": (body) => ({ body: (stored = { ...stored, ...body }) }),
      "GET /novels/12/": { body: novelDetail() },
    });
    renderPage("/chapters/301/edit");

    expect(await screen.findByLabelText("Content")).toHaveValue("Line one\n\nLine two");
    fireEvent.change(screen.getByLabelText("Chapter title"), { target: { value: "New" } });
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));
    fireEvent.click(await screen.findByRole("button", { name: "Confirm" }));

    await screen.findByRole("heading", { level: 1, name: "New" });
    expect(callsTo(fetchMock, "PATCH", "/chapters/301/")).toEqual([
      { title: "New", content_html: "<p>Line one</p><p>Line two</p>" },
    ]);
  });
});

describe("ChapterEditorPage images (req_010)", () => {
  const IMAGE = { id: 88, url: "/media/chapters/0a1b2c3d.webp", width: 1200, height: 800, size_bytes: 1000 };

  it("TC-004-07 inserts an uploaded image where the cursor is and previews it", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /images/": { status: 201, body: IMAGE },
      "POST /chapters/preview/": (body) => ({ body }),
    });
    renderPage("/novels/12/chapters/new");
    const content = await screen.findByLabelText("Content");
    fireEvent.change(screen.getByLabelText("Chapter title"), { target: { value: "Chapter 1" } });
    fireEvent.change(content, { target: { value: "First paragraph\n\nSecond paragraph" } });
    content.setSelectionRange(15, 15); // end of "First paragraph"

    const file = new File(["x"], "map.png", { type: "image/png" });
    fireEvent.change(screen.getByLabelText("Insert image"), { target: { files: [file] } });

    await waitFor(() => expect(content.value).toBe(
      "First paragraph\n\n[image: /media/chapters/0a1b2c3d.webp]\n\nSecond paragraph",
    ));
    expect(callsTo(fetchMock, "POST", "/images/")[0].get("file")).toBe(file);
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));
    await screen.findByRole("heading", { name: "Preview" });
    expect(screen.getByTestId("chapter-content").querySelector("img").getAttribute("src")).toBe(IMAGE.url);
  });

  it("rejects a GIF before uploading it", async () => {
    const fetchMock = mockApi(signedIn());
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Content");

    fireEvent.change(screen.getByLabelText("Insert image"), {
      target: { files: [new File(["x"], "anim.gif", { type: "image/gif" })] },
    });

    expect(await screen.findByText("Only JPG, PNG and WebP images are accepted.")).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/images/")).toEqual([]);
  });
});

describe("ChapterEditorPage unsaved work (req_004)", () => {
  const leaveIsBlocked = () => {
    const event = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(event);
    return event.defaultPrevented;
  };

  async function typeChapter(title, text) {
    fireEvent.change(await screen.findByLabelText("Chapter title"), { target: { value: title } });
    fireEvent.change(screen.getByLabelText("Content"), { target: { value: text } });
  }

  it("TC-004-08 what was typed comes back after leaving the page", async () => {
    mockApi(signedIn());
    const first = renderPage("/novels/12/chapters/new");
    await typeChapter("Chapter 1", "Hello world");
    first.unmount();

    renderPage("/novels/12/chapters/new");

    expect(await screen.findByLabelText("Chapter title")).toHaveValue("Chapter 1");
    expect(screen.getByLabelText("Content")).toHaveValue("Hello world");
    expect(screen.getByText("Restored your unsaved draft from earlier in this tab.")).toBeInTheDocument();
  });

  it("TC-004-08 Discard brings back the saved chapter and forgets the draft", async () => {
    mockApi({
      ...signedIn(),
      "GET /chapters/301/": { body: chapterDetail({ id: 301, title: "Old", content_html: "<p>Old text</p>", is_owner: true }) },
    });
    const first = renderPage("/chapters/301/edit");
    await typeChapter("New", "New text");
    first.unmount();
    const second = renderPage("/chapters/301/edit");
    expect(await screen.findByLabelText("Chapter title")).toHaveValue("New");

    fireEvent.click(screen.getByRole("button", { name: "Discard" }));

    expect(screen.getByLabelText("Chapter title")).toHaveValue("Old");
    expect(screen.getByLabelText("Content")).toHaveValue("Old text");
    second.unmount();
    renderPage("/chapters/301/edit");
    expect(await screen.findByLabelText("Chapter title")).toHaveValue("Old");
    expect(screen.queryByText(/Restored your unsaved draft/)).toBeNull();
  });

  it("TC-004-08 nothing is restored after Confirm", async () => {
    const published = chapterDetail({ id: 400, title: "Chapter 1", content_html: "<p>Hello world</p>", is_owner: true });
    mockApi({
      ...signedIn(),
      "POST /chapters/preview/": (body) => ({ body }),
      "POST /novels/12/chapters/": { status: 201, body: published },
      "GET /chapters/400/": { body: published },
    });
    const first = renderPage("/novels/12/chapters/new");
    await typeChapter("Chapter 1", "Hello world");
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));
    fireEvent.click(await screen.findByRole("button", { name: "Confirm" }));
    await screen.findByRole("heading", { level: 1, name: "Chapter 1" });
    first.unmount();

    renderPage("/novels/12/chapters/new");

    expect(await screen.findByLabelText("Chapter title")).toHaveValue("");
    expect(screen.getByLabelText("Content")).toHaveValue("");
  });

  it("TC-004-08 signing out forgets the draft", async () => {
    mockApi({ ...signedIn(), "POST /auth/logout/": { status: 204 }, "GET /home/": { body: { recently_updated: [], recommended: { most_liked: [], most_read: [] }, liked_recently_updated: null } } });
    renderPage("/novels/12/chapters/new");
    await typeChapter("Chapter 1", "Hello world");
    expect(sessionStorage.length).toBe(1);

    fireEvent.click(screen.getByRole("link", { name: "Your profile" })); // Sign out is on the Profile page (req_031)
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    await waitFor(() => expect(sessionStorage.length).toBe(0));
  });

  it("TC-004-09 closing the tab asks first only when there are unsaved changes", async () => {
    mockApi(signedIn());
    renderPage("/novels/12/chapters/new");
    await screen.findByLabelText("Chapter title");
    expect(leaveIsBlocked()).toBe(false);

    await typeChapter("Chapter 1", "Hello");

    expect(leaveIsBlocked()).toBe(true);
  });
});
