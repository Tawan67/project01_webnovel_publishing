import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { TAGS, novelCard } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const page = (results, fields = {}) => ({ body: { count: results.length, next: null, previous: null, results, ...fields } });

describe("SearchPage (TC-015-11)", () => {
  it("TC-015-11 reads the query and tags from the URL and sends them to GET /novels/", async () => {
    mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/?q=dark+magic&tags=romance": page([novelCard({ title: "Dark Magic Academy" })]),
    });
    renderPage("/search?q=dark+magic&tags=romance");

    expect(await screen.findByRole("heading", { level: 2, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Search titles" })).toHaveValue("dark magic");
    expect(await screen.findByRole("checkbox", { name: "romance" })).toBeChecked();
    expect(screen.getByLabelText("Sort by")).toHaveValue("");
    expect(screen.getByText("1 novel")).toBeInTheDocument();
  });

  it("TC-015-11 without a query it asks for one and does not call GET /novels/", async () => {
    const fetchMock = mockApi({ ...GUEST, "GET /tags/": { body: TAGS } });
    renderPage("/search");

    expect(await screen.findByText(/Type a title/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "browse" })).toHaveAttribute("href", "/novels");
    expect(fetchMock.mock.calls.some(([url]) => url.startsWith("/api/v1/novels/"))).toBe(false);
  });

  it("TC-015-11 submitting a new query keeps the tags and shows the results", async () => {
    mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/?q=old&tags=drama": page([]),
      "GET /novels/?q=sword&tags=drama": page([novelCard({ id: 3, title: "Sword Saint" })]),
    });
    renderPage("/search?q=old&tags=drama");

    expect(await screen.findByText("No titles match your search.")).toBeInTheDocument();
    const box = screen.getByRole("searchbox", { name: "Search titles" });
    fireEvent.change(box, { target: { value: "  sword " } });
    fireEvent.submit(box.form);

    expect(await screen.findByRole("heading", { name: "Sword Saint" })).toBeInTheDocument();
  });

  it("TC-015-11 the header search box opens /search with the query; the mobile icon links to /search", async () => {
    const fetchMock = mockApi({
      ...GUEST,
      "GET /tags/": { body: TAGS },
      "GET /novels/": page([]),
      "GET /novels/?q=magic": page([novelCard({ title: "Magic Love" })]),
    });
    renderPage("/novels");

    const header = within(screen.getByRole("navigation", { name: "Site" }));
    expect(header.getByRole("link", { name: "Search" })).toHaveAttribute("href", "/search");
    const box = header.getByRole("searchbox", { name: "Search titles" });
    fireEvent.change(box, { target: { value: "magic" } });
    fireEvent.submit(box.form);

    expect(await screen.findByRole("heading", { level: 1, name: "Search" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { level: 2, name: "Magic Love" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "GET", "/novels/?q=magic")).toHaveLength(1);
    // On /search the header has no second search box.
    expect(screen.getAllByRole("searchbox")).toHaveLength(1);
  });
});
