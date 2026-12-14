import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { chapterDetail, comment, novelDetail } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const READER = signedIn({ id: 9, display_name: "Ploy", active_role: "READER" });
const CHAPTER = {
  "GET /chapters/301/": { body: chapterDetail() },
  "GET /chapters/301/comments/": {
    body: { count: 2, next: null, previous: null, results: [
      comment({ id: 77, user: { id: 9, display_name: "Ploy", avatar_url: "" }, can_edit: true, can_delete: true }),
      comment({ id: 78, user: { id: 3, display_name: "Troll", avatar_url: "" }, body: "Spam" }),
    ] },
  },
};

async function sendReport(buttonName, reason) {
  fireEvent.click(await screen.findByRole("button", { name: buttonName }));
  const dialog = screen.getByRole("dialog");
  fireEvent.change(within(dialog).getByLabelText("Why are you reporting it?"), { target: { value: reason } });
  fireEvent.click(within(dialog).getByRole("button", { name: "Send report" }));
  return dialog;
}

describe("ReportButton (req_024)", () => {
  it("TC-024-13 a reader reports a chapter with a reason", async () => {
    const fetchMock = mockApi({
      ...READER, ...CHAPTER,
      "POST /reports/": { status: 201, body: { id: 40, status: "OPEN", created_at: "2026-12-07T15:10:00Z" } },
    });
    renderPage("/chapters/301");

    await sendReport("Report chapter", "Copied from another site");

    expect(await screen.findByRole("status")).toHaveTextContent("Report sent");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(callsTo(fetchMock, "POST", "/reports/")).toEqual([
      { target_type: "CHAPTER", target_id: 301, reason: "Copied from another site" },
    ]);
  });

  it("TC-024-13 reports someone else's comment, but not the user's own", async () => {
    const fetchMock = mockApi({
      ...READER, ...CHAPTER,
      "POST /reports/": { status: 201, body: { id: 41, status: "OPEN", created_at: "2026-12-07T15:10:00Z" } },
    });
    renderPage("/chapters/301");

    const list = await screen.findByRole("list", { name: "Comments" });
    expect(within(list).getAllByRole("button", { name: "Report comment" })).toHaveLength(1);
    await sendReport("Report comment", "Spam");

    await waitFor(() => expect(callsTo(fetchMock, "POST", "/reports/")).toEqual([
      { target_type: "COMMENT", target_id: 78, reason: "Spam" },
    ]));
  });

  it("TC-024-13 says the item was already reported on 409", async () => {
    mockApi({
      ...READER,
      "GET /novels/12/": { body: novelDetail() },
      "GET /novels/12/chapters/": { body: [] },
      "POST /reports/": { status: 409, body: { error: { code: "REPORT_ALREADY_OPEN", message: "x", details: {} } } },
    });
    renderPage("/novels/12");

    const dialog = await sendReport("Report novel", "Plagiarised");

    expect(await within(dialog).findByText("You already reported this. An admin will review it.")).toBeInTheDocument();
  });

  it("TC-024-13 shows the reason error and keeps Send disabled for an empty reason", async () => {
    mockApi({
      ...READER, ...CHAPTER,
      "POST /reports/": { status: 400, body: { error: { code: "VALIDATION_ERROR", message: "Invalid input.",
        details: { reason: ["Ensure this field has no more than 500 characters."] } } } },
    });
    renderPage("/chapters/301");

    fireEvent.click(await screen.findByRole("button", { name: "Report chapter" }));
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByRole("button", { name: "Send report" })).toBeDisabled();
    fireEvent.change(within(dialog).getByLabelText("Why are you reporting it?"), { target: { value: "x" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Send report" }));

    expect(await within(dialog).findByText("Ensure this field has no more than 500 characters.")).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("TC-024-13 guests and owners get no Report button", async () => {
    mockApi({ ...GUEST, ...CHAPTER });
    const { unmount } = renderPage("/chapters/301");
    await screen.findByRole("list", { name: "Comments" });
    expect(screen.queryByRole("button", { name: /^Report/ })).toBeNull();
    unmount();

    mockApi({
      ...signedIn({ id: 5, active_role: "WRITER" }),
      "GET /novels/12/": { body: novelDetail({ is_owner: true }) },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/novels/12");
    await screen.findByRole("heading", { level: 1, name: "Dark Magic Academy" });
    expect(screen.queryByRole("button", { name: "Report novel" })).toBeNull();
  });
});
