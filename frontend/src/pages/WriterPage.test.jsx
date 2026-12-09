import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelCard, novelDetail } from "../test/fixtures.js";
import { GUEST, mockApi } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const WRITER = {
  writer: { id: 5, display_name: "Tawan", avatar_url: "" }, novel_count: 2, total_likes: 1, joined_at: "2026-12-01T03:00:00Z",
};
const page = (results, fields = {}) => ({ body: { count: results.length, next: null, previous: null, results, ...fields } });

describe("WriterPage (TC-016-04)", () => {
  it("TC-016-04 shows the writer's name, counts and novels from GET /novels/?writer=", async () => {
    mockApi({
      ...GUEST,
      "GET /writers/5/": { body: WRITER },
      "GET /novels/?writer=5": page([novelCard({ title: "Dark Magic Academy" }), novelCard({ id: 13, title: "Sword Saint" })]),
    });
    renderPage("/writers/5");

    expect(await screen.findByRole("heading", { level: 1, name: "Tawan" })).toBeInTheDocument();
    expect(screen.getByText(/2 novels · 1 like · Member since/)).toBeInTheDocument();
    expect(await screen.findByRole("heading", { level: 2, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Sword Saint" })).toBeInTheDocument();
  });

  it("TC-016-04 the page number comes from the URL", async () => {
    mockApi({
      ...GUEST,
      "GET /writers/5/": { body: WRITER },
      "GET /novels/?writer=5&page=2": page([novelCard({ title: "Page two" })], { count: 21, previous: "/x" }),
    });
    renderPage("/writers/5?page=2");

    expect(await screen.findByRole("heading", { name: "Page two" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Previous page" })).toHaveAttribute("href", "/writers/5");
  });

  it("TC-016-04 unknown or banned writer shows Not found", async () => {
    mockApi({ ...GUEST, "GET /writers/9/": { status: 404, body: { error: { code: "NOT_FOUND" } } } });
    renderPage("/writers/9");

    expect(await screen.findByRole("heading", { name: "Not found" })).toBeInTheDocument();
  });

  it("TC-016-04 the writer name on a novel page links to the writer page", async () => {
    mockApi({
      ...GUEST,
      "GET /novels/12/": { body: novelDetail() },
      "GET /novels/12/chapters/": { body: [] },
    });
    renderPage("/novels/12");

    expect(await screen.findByRole("link", { name: "Tawan" })).toHaveAttribute("href", "/writers/5");
  });
});
