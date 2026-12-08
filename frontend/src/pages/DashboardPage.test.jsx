import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelCard } from "../test/fixtures.js";
import { mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

describe("DashboardPage (req_017)", () => {
  it("TC-017-08 lists my novels with create / add chapter / upload links", async () => {
    mockApi({
      ...signedIn(),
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

    await screen.findByText("Tawan");
    expect(screen.queryByRole("link", { name: "Dashboard" })).toBeNull();
  });
});
