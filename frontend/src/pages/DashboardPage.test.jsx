import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelCard } from "../test/fixtures.js";
import { callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const page = (results) => ({ body: { count: results.length, next: null, previous: null, results } });
const NOTHING_DELETED = { "GET /me/novels/?deleted=true": page([]) };

describe("DashboardPage (req_017)", () => {
  it("TC-017-08 lists my novels with create / add chapter / upload links", async () => {
    mockApi({
      ...signedIn(), ...NOTHING_DELETED,
      "GET /me/novels/": {
        body: { count: 1, next: null, previous: null, results: [{ ...novelCard(), draft_count: 2, scheduled_count: 0 }] },
      },
    });
    renderPage("/dashboard");

    expect(await screen.findByRole("link", { name: "Dark Magic Academy" })).toHaveAttribute("href", "/novels/12");
    expect(screen.getByRole("link", { name: "Create novel" })).toHaveAttribute("href", "/novels/new");
    expect(screen.getByRole("link", { name: "Add chapter to Dark Magic Academy" }))
      .toHaveAttribute("href", "/novels/12/chapters/new");
    expect(screen.getByRole("link", { name: "Upload files to Dark Magic Academy" }))
      .toHaveAttribute("href", "/novels/12/chapters/upload");
    expect(screen.getByText(/2 drafts/)).toBeInTheDocument();
  });

  it("shows the Dashboard link in the header only in the Writer role", async () => {
    mockApi({ ...signedIn({ active_role: "READER" }), "GET /home/": { body: { recently_updated: [] } } });
    renderPage("/");

    await screen.findByRole("link", { name: "Your profile" }); // header is loaded for the signed-in user
    expect(screen.queryByRole("link", { name: "Dashboard" })).toBeNull();
  });

  it("TC-029-09 lists recently deleted novels with the deadline and restores one", async () => {
    let restored = false;
    const deleted = { ...novelCard({ id: 14, title: "Old Draft" }), draft_count: 0, scheduled_count: 0,
      deleted_at: "2026-12-08T03:00:00Z", restore_until: "2026-12-11T03:00:00Z" };
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /me/novels/": () => page(restored ? [{ ...deleted, deleted_at: null }] : []),
      "GET /me/novels/?deleted=true": () => page(restored ? [] : [deleted]),
      "POST /novels/14/restore/": () => {
        restored = true;
        return { body: deleted };
      },
    });
    renderPage("/dashboard");

    const section = await screen.findByRole("region", { name: "Recently deleted novels" });
    expect(within(section).getByText("Old Draft")).toBeInTheDocument();
    expect(within(section).getByText(/can be restored until 11 Dec 2026, 10:00/)).toBeInTheDocument();

    fireEvent.click(within(section).getByRole("button", { name: "Restore Old Draft" }));

    expect(await screen.findByRole("link", { name: "Old Draft" })).toHaveAttribute("href", "/novels/14");
    expect(screen.queryByRole("region", { name: "Recently deleted novels" })).toBeNull();
    expect(callsTo(fetchMock, "POST", "/novels/14/restore/")).toHaveLength(1);
  });
});
