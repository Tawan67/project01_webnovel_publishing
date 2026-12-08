import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { GUEST, mockApi } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const EMPTY_HOME = {
  "GET /home/": { body: { recently_updated: [], recommended: { most_liked: [], most_read: [] }, liked_recently_updated: null } },
};

describe("BannedPage", () => {
  it("TC-013-19 a site-banned user is sent from any page to /banned with the end date", async () => {
    mockApi({
      ...EMPTY_HOME,
      "GET /me/": {
        status: 403,
        body: { error: { code: "ACCOUNT_BANNED", message: "This account is banned.", details: { expires_at: "2026-12-14T15:20:00Z" } } },
      },
    });
    renderPage("/");

    expect(await screen.findByRole("heading", { name: "Account banned" })).toBeInTheDocument();
    expect(screen.getByText(/banned until 14 Dec 2026, 22:20/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in" })).toBeInTheDocument(); // signed out
  });

  it("TC-013-19 a permanent ban says so", async () => {
    mockApi({
      ...EMPTY_HOME,
      "GET /me/": { status: 403, body: { error: { code: "ACCOUNT_BANNED", message: "", details: { expires_at: null } } } },
    });
    renderPage("/");

    expect(await screen.findByText(/banned permanently/)).toBeInTheDocument();
  });

  it("TC-013-19 the Google sign-in redirect shows the date from ?until=", async () => {
    mockApi(GUEST);
    renderPage("/banned?until=2026-12-14T15%3A20%3A00Z");

    expect(await screen.findByText(/banned until 14 Dec 2026, 22:20/)).toBeInTheDocument();
  });

  it("TC-013-19 a blocked email gets its own message", async () => {
    mockApi(GUEST);
    renderPage("/banned?reason=email_blocked");

    expect(await screen.findByRole("heading", { name: "Sign-up blocked" })).toBeInTheDocument();
    expect(screen.getByText(/email address is blocked/)).toBeInTheDocument();
  });

  it("TC-013-19 the redirect also happens when another request sees the ban first", async () => {
    const banned = {
      status: 403,
      body: { error: { code: "ACCOUNT_BANNED", message: "", details: { expires_at: "2026-12-14T15:20:00Z" } } },
    };
    // The session is already gone when /me/ is answered, so /me/ says "guest"; /home/ carried the ban.
    mockApi({ ...GUEST, "GET /home/": banned });
    renderPage("/");

    expect(await screen.findByRole("heading", { name: "Account banned" })).toBeInTheDocument();
  });
});
