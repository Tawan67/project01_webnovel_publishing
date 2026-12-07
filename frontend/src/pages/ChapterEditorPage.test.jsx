import { fireEvent, screen } from "@testing-library/react";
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
