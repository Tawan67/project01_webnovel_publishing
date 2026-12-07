import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelCard } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const HOME = {
  "GET /home/": {
    body: {
      recently_updated: [novelCard({ id: 1, title: "Newest" }), novelCard({ id: 2, title: "Older" })],
      recommended: { most_liked: [], most_read: [] },
      liked_recently_updated: null,
    },
  },
};

describe("HomePage", () => {
  it("TC-008-01 lists recently updated novels in the order the API returns", async () => {
    mockApi({ ...GUEST, ...HOME });
    renderPage("/");

    const section = await screen.findByRole("region", { name: "Recently updated" });
    const links = await within(section).findAllByRole("link");
    expect(links.map((a) => a.textContent)).toEqual(["Newest", "Older"]);
    expect(links[0]).toHaveAttribute("href", "/novels/1");
  });

  it("TC-003-08 guest sees no role switch, only Sign in", async () => {
    mockApi({ ...GUEST, ...HOME });
    renderPage("/");

    expect(await screen.findByRole("link", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryByRole("group", { name: "Role" })).toBeNull();
  });

  it("TC-003-08 signed-in user switches role without a reload", async () => {
    const fetchMock = mockApi({
      ...signedIn({ active_role: "READER" }),
      ...HOME,
      "POST /me/role/": (body) => ({ body: { ...signedIn()["GET /me/"].body, active_role: body.role } }),
    });
    renderPage("/");

    const writer = await screen.findByRole("button", { name: "Writer" });
    expect(writer).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByRole("link", { name: "Create novel" })).toBeNull();

    fireEvent.click(writer);

    await waitFor(() => expect(writer).toHaveAttribute("aria-pressed", "true"));
    expect(screen.getByRole("link", { name: "Create novel" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/me/role/")).toEqual([{ role: "WRITER" }]);
  });
});
