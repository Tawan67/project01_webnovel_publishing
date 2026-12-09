import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelCard } from "../test/fixtures.js";
import { GUEST, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const page = (results) => ({ body: { count: results.length, next: null, previous: null, results } });

describe("LikesPage (TC-021-04)", () => {
  it("TC-021-04 lists the novels from GET /me/likes/", async () => {
    mockApi({ ...signedIn(), "GET /me/likes/": page([novelCard({ title: "Dark Magic Academy" })]) });
    renderPage("/likes");

    expect(await screen.findByRole("heading", { level: 2, name: "Dark Magic Academy" })).toBeInTheDocument();
    expect(screen.getByText("1 novel")).toBeInTheDocument();
  });

  it("TC-021-04 says so when nothing is liked yet", async () => {
    mockApi({ ...signedIn(), "GET /me/likes/": page([]) });
    renderPage("/likes");

    expect(await screen.findByText(/You have not liked any novels yet/)).toBeInTheDocument();
  });

  it("TC-021-04 guests are asked to sign in and come back to /likes", async () => {
    mockApi(GUEST);
    renderPage("/likes");

    expect(await screen.findByRole("link", { name: "sign in" })).toHaveAttribute("href", "/signin?next=%2Flikes");
  });

  it("TC-021-04 the Profile page links to the liked list and the user's writer page", async () => {
    mockApi(signedIn());
    renderPage("/profile");

    expect(await screen.findByRole("link", { name: "Liked novels" })).toHaveAttribute("href", "/likes");
    expect(screen.getByRole("link", { name: "Your writer page" })).toHaveAttribute("href", "/writers/5");
  });
});
