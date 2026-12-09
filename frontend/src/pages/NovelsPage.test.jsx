import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { TAGS, novelCard, novelDetail } from "../test/fixtures.js";
import { GUEST, mockApi } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const page = (results, fields = {}) => ({ body: { count: results.length, next: null, previous: null, results, ...fields } });

describe("NovelsPage (TC-020-16)", () => {
  it("TC-020-16 reads the filters from the URL and sends them to GET /novels/", async () => {
    mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/?tags=romance&sort=likes": page([novelCard({ title: "Love Story", tags: [TAGS[3]] })]),
    });
    renderPage("/novels?tags=romance&sort=likes");

    expect(await screen.findByRole("heading", { level: 2, name: "Love Story" })).toBeInTheDocument();
    expect(await screen.findByRole("checkbox", { name: "romance" })).toBeChecked();
    expect(screen.getByLabelText("Sort by")).toHaveValue("likes");
    expect(screen.getByText("1 novel")).toBeInTheDocument();
  });

  it("TC-020-16 changing a filter updates the URL and the list", async () => {
    mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/": page([novelCard({ id: 1, title: "Any" })]),
      "GET /novels/?tags=drama": page([novelCard({ id: 2, title: "Drama only" })]),
      "GET /novels/?tags=drama&type=TRANSLATED": page([]),
    });
    renderPage("/novels");

    await screen.findByRole("heading", { name: "Any" });
    fireEvent.click(await screen.findByRole("checkbox", { name: "drama" }));
    expect(await screen.findByRole("heading", { name: "Drama only" })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Type"), { target: { value: "TRANSLATED" } });
    expect(await screen.findByText("No novels match these filters.")).toBeInTheDocument();
  });

  it("shows page links when there are more results", async () => {
    mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/?page=2": page([novelCard()], { count: 25, previous: "/api/v1/novels/", next: null }),
    });
    renderPage("/novels?page=2");

    const pages = await screen.findByRole("navigation", { name: "Pages" });
    expect(within(pages).getByRole("link", { name: "Previous page" })).toHaveAttribute("href", "/novels");
    expect(within(pages).queryByRole("link", { name: "Next page" })).toBeNull();
  });

  it("TC-020-16 a tag on the novel page links to the filtered list", async () => {
    mockApi({
      ...GUEST,
      "GET /novels/12/": { body: novelDetail({ tags: [TAGS[3]] }) },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/novels/12");

    const tags = await screen.findByRole("list", { name: "Tags" });
    expect(within(tags).getByRole("link", { name: "romance" })).toHaveAttribute("href", "/novels?tags=romance");
  });
});
