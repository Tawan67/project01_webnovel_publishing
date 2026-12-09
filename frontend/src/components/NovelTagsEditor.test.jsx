import { fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { TAGS, novelDetail } from "../test/fixtures.js";
import { callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const fill = (label, value) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const owned = (fields = {}) => novelDetail({ id: 12, is_owner: true, tags: [TAGS[3]], ...fields });

describe("Novel form tags (TC-020-15)", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-09T03:00:00Z"));
    vi.spyOn(window, "confirm").mockReturnValue(true);
  });
  afterEach(() => vi.useRealTimers());

  it("TC-020-15 sends the picked tags when creating a novel", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /tags/": { body: TAGS },
      "POST /novels/": { status: 201, body: novelDetail({ id: 77 }) },
      "GET /novels/77/": { body: novelDetail({ id: 77 }) },
      "GET /novels/77/chapters/": { body: [] },
    });
    renderPage("/novels/new");

    fireEvent.click(await screen.findByRole("checkbox", { name: "romance" }));
    fireEvent.click(screen.getByRole("checkbox", { name: "glue" }));
    fill("Title", "My Novel");
    fill("Author name", "Mira");
    fireEvent.click(screen.getByRole("button", { name: "Create novel" }));

    await screen.findByRole("heading", { level: 1 });
    expect(callsTo(fetchMock, "POST", "/novels/")[0].tag_ids).toEqual([1, 3]);
  });

  it("TC-020-15 saves an existing novel's tags on their own with PUT /tags/", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /tags/": { body: TAGS },
      "GET /novels/12/": { body: owned() },
      "PUT /novels/12/tags/": ({ tag_ids }) => ({
        body: { tags: TAGS.filter((t) => tag_ids.includes(t.id)), tags_changed_at: "2026-12-09T03:00:00Z",
          next_tag_change_at: "2026-12-16T03:00:00Z" },
      }),
    });
    renderPage("/novels/12/edit");

    expect(await screen.findByRole("checkbox", { name: "romance" })).toBeChecked();
    const save = screen.getByRole("button", { name: "Save tags" });
    expect(save).toBeDisabled(); // nothing changed yet
    fireEvent.click(screen.getByRole("checkbox", { name: "drama" }));
    fireEvent.click(save);

    expect(await screen.findByText("You can change tags again on 16 Dec 2026, 10:00.")).toBeInTheDocument();
    expect(callsTo(fetchMock, "PUT", "/novels/12/tags/")).toEqual([{ tag_ids: [1, 4] }]);
    expect(screen.getByRole("checkbox", { name: "drama" })).toBeDisabled();
    expect(window.confirm).toHaveBeenCalled();
  });

  it("TC-020-15 locks the tags during the cooldown and shows when they unlock", async () => {
    mockApi({
      ...signedIn(),
      "GET /tags/": { body: TAGS },
      "GET /novels/12/": { body: owned({ tags_changed_at: "2026-12-05T03:00:00Z", next_tag_change_at: "2026-12-12T03:00:00Z" }) },
    });
    renderPage("/novels/12/edit");

    expect(await screen.findByText("You can change tags again on 12 Dec 2026, 10:00.")).toBeInTheDocument();
    for (const name of ["comedy", "drama", "glue", "romance"]) {
      expect(screen.getByRole("checkbox", { name })).toBeDisabled();
    }
    expect(screen.getByRole("button", { name: "Save tags" })).toBeDisabled();
  });

  it("does not send tag_ids when saving the rest of an existing novel", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /tags/": { body: TAGS },
      "GET /novels/12/": { body: owned() },
      "PATCH /novels/12/": { body: owned() },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/novels/12/edit");

    fireEvent.click(await screen.findByRole("button", { name: "Save changes" }));

    await screen.findByRole("heading", { level: 1, name: "Dark Magic Academy" });
    expect(callsTo(fetchMock, "PATCH", "/novels/12/")[0]).not.toHaveProperty("tag_ids");
  });
});
