import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelDetail } from "../test/fixtures.js";
import { callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const chapter = (id, title, fields = {}) => ({
  id, position: id - 500, file_name: `${title}.txt`, title, content_html: `<p>Text of ${title}</p>`,
  reviewed: false, publish_at: null, ...fields,
});
const batch = (chapters, fields = {}) => ({
  id: 14, novel_id: 12, status: "PREVIEW", sort_mode: "UPLOAD_ORDER", schedule_mode: null, chapters,
  created_at: "2026-12-08T03:00:00Z", ...fields,
});
const UPLOADED = batch([chapter(501, "Ch 10"), chapter(502, "Ch 2"), chapter(503, "Ch 1")]);

async function uploadFiles(names) {
  const files = names.map((name) => new File(["text"], name, { type: "text/plain" }));
  fireEvent.change(await screen.findByLabelText("Chapter files"), { target: { files } });
  fireEvent.click(screen.getByRole("button", { name: "Upload" }));
  return files;
}

const listedTitles = () =>
  within(screen.getByRole("list", { name: "Chapters to publish" })).getAllByRole("listitem")
    .map((item) => item.querySelector("p").textContent);

describe("ChapterUploadPage (req_005)", () => {
  it("TC-005-01 uploads the chosen files in order and lists the chapters", async () => {
    const fetchMock = mockApi({ ...signedIn(), "POST /novels/12/batches/": { status: 201, body: UPLOADED } });
    renderPage("/novels/12/chapters/upload");

    const files = await uploadFiles(["Ch 10.txt", "Ch 2.txt", "Ch 1.txt"]);

    expect(await screen.findByRole("heading", { name: "Check 3 chapters" })).toBeInTheDocument();
    expect(listedTitles()).toEqual(["Ch 10", "Ch 2", "Ch 1"]);
    expect(callsTo(fetchMock, "POST", "/novels/12/batches/")[0].getAll("files")).toEqual(files);
  });

  it("TC-005-02 refuses other file types before uploading", async () => {
    const fetchMock = mockApi(signedIn());
    renderPage("/novels/12/chapters/upload");

    await uploadFiles(["notes.pdf"]);

    expect(screen.getByRole("alert")).toHaveTextContent("Only .txt and .docx files are accepted: notes.pdf");
    expect(callsTo(fetchMock, "POST", "/novels/12/batches/")).toEqual([]);
  });

  it("TC-005-06 switching to alphabetical order shows the API's new order", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /novels/12/batches/": { status: 201, body: UPLOADED },
      "PATCH /batches/14/": {
        body: batch([chapter(503, "Ch 1"), chapter(502, "Ch 2"), chapter(501, "Ch 10")], { sort_mode: "ALPHABETICAL" }),
      },
    });
    renderPage("/novels/12/chapters/upload");
    await uploadFiles(["Ch 10.txt", "Ch 2.txt", "Ch 1.txt"]);

    fireEvent.change(await screen.findByLabelText("Order"), { target: { value: "ALPHABETICAL" } });

    await screen.findByText("Ch 1");
    expect(listedTitles()).toEqual(["Ch 1", "Ch 2", "Ch 10"]);
    expect(callsTo(fetchMock, "PATCH", "/batches/14/")).toEqual([{ sort_mode: "ALPHABETICAL" }]);
  });

  it("TC-005-07 moving a chapter sends the manual order", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /novels/12/batches/": { status: 201, body: UPLOADED },
      "PATCH /batches/14/": (body) => ({
        body: batch(body.chapter_ids.map((id) => UPLOADED.chapters.find((c) => c.id === id)), { sort_mode: "MANUAL" }),
      }),
    });
    renderPage("/novels/12/chapters/upload");
    await uploadFiles(["Ch 10.txt", "Ch 2.txt", "Ch 1.txt"]);

    fireEvent.click(await screen.findByRole("button", { name: "Move Ch 1 up" }));

    await screen.findByRole("button", { name: "Move Ch 1 down" });
    expect(callsTo(fetchMock, "PATCH", "/batches/14/")).toEqual([{ sort_mode: "MANUAL", chapter_ids: [501, 503, 502] }]);
  });

  it("TC-005-09 editing a chapter in the preview saves the edited title and content", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /novels/12/batches/": { status: 201, body: UPLOADED },
      "PATCH /batches/14/chapters/501/": (body) => ({
        body: chapter(501, body.title, { content_html: body.content_html, reviewed: true }),
      }),
    });
    renderPage("/novels/12/chapters/upload");
    await uploadFiles(["Ch 10.txt", "Ch 2.txt", "Ch 1.txt"]);
    fireEvent.click(await screen.findByRole("button", { name: "Review one by one" }));
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));

    fireEvent.change(screen.getByLabelText("Chapter title"), { target: { value: "Ch 10 — Rain" } });
    fireEvent.change(screen.getByLabelText("Content"), { target: { value: "New text" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByRole("heading", { name: "Ch 10 — Rain" })).toBeInTheDocument();
    expect(screen.getByTestId("chapter-content").innerHTML).toBe("<p>New text</p>");
    expect(callsTo(fetchMock, "PATCH", "/batches/14/chapters/501/")).toEqual([
      { title: "Ch 10 — Rain", content_html: "<p>New text</p>", reviewed: true },
    ]);
  });

  it("TC-005-10 Skip publishes everything and opens the novel", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /novels/12/batches/": { status: 201, body: UPLOADED },
      "POST /batches/14/confirm/": { body: { ...UPLOADED, status: "CONFIRMED", schedule_mode: "NOW" } },
      "GET /novels/12/": { body: novelDetail() },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/novels/12/chapters/upload");
    await uploadFiles(["Ch 10.txt", "Ch 2.txt", "Ch 1.txt"]);
    fireEvent.click(await screen.findByRole("button", { name: "Review one by one" }));

    fireEvent.click(await screen.findByRole("button", { name: "Skip — publish all now" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/batches/14/confirm/")).toEqual([{ schedule: { mode: "NOW" } }]);
  });

  it("shows which files the API rejected", async () => {
    mockApi({
      ...signedIn(),
      "POST /novels/12/batches/": {
        status: 415,
        body: { error: { code: "UNSUPPORTED_FILE_TYPE", message: "Some files could not be read.", details: { files: ["old.txt"] } } },
      },
    });
    renderPage("/novels/12/chapters/upload");

    await uploadFiles(["old.txt"]);

    expect(await screen.findByRole("alert")).toHaveTextContent("Some files could not be read. old.txt");
  });
});
