import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { GUEST, mockApi } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

describe("SignInPage", () => {
  it("TC-017-01 offers only Continue with Google, no password field", async () => {
    mockApi(GUEST);
    const { container } = renderPage("/signin?next=/novels/12");

    const google = await screen.findByRole("link", { name: /continue with google/i });
    expect(google).toHaveAttribute("href", "/api/v1/auth/google/login/?next=%2Fnovels%2F12");
    expect(container.querySelector('input[type="password"]')).toBeNull();
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("ignores an off-site next (no open redirect)", async () => {
    mockApi(GUEST);
    renderPage("/signin?next=//evil.example.com");

    const google = await screen.findByRole("link", { name: /continue with google/i });
    expect(google).toHaveAttribute("href", "/api/v1/auth/google/login/?next=%2F");
  });

  it("explains a cancelled sign-in", async () => {
    mockApi(GUEST);
    renderPage("/signin?error=cancelled");

    expect(await screen.findByRole("alert")).toHaveTextContent(/cancelled/i);
  });
});
