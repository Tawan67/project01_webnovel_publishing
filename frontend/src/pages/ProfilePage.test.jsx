import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { callsTo, GUEST, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const HOME = { "GET /home/": { body: { recently_updated: [], liked_recently_updated: [], recommended: { most_liked: [], most_read: [] } } } };
const ME = signedIn()["GET /me/"].body;
const site = () => screen.getByRole("navigation", { name: "Site" });

describe("Site header (req_031)", () => {
  it("TC-031-01 a signed-in user's avatar links to the Profile page; no role switch in the header", async () => {
    mockApi({ ...signedIn({ avatar_url: "https://lh3.googleusercontent.com/a/x" }), ...HOME });
    renderPage("/");

    const profile = await within(site()).findByRole("link", { name: "Your profile" });
    expect(profile).toHaveAttribute("href", "/profile");
    expect(profile.querySelector("img")).toHaveAttribute("src", "https://lh3.googleusercontent.com/a/x");
    expect(within(site()).queryByRole("group", { name: "Role" })).toBeNull();
    expect(within(site()).queryByRole("button", { name: "Sign out" })).toBeNull();
  });

  it("TC-031-01 without a Google picture the avatar is the first letter of the display name", async () => {
    mockApi({ ...signedIn({ avatar_url: "", display_name: "ploy" }), ...HOME });
    renderPage("/");

    const profile = await within(site()).findByRole("link", { name: "Your profile" });
    expect(profile).toHaveTextContent("P");
  });

  it("TC-031-01 a guest sees Sign in instead of an avatar", async () => {
    mockApi({ ...GUEST, ...HOME });
    renderPage("/");

    expect(await within(site()).findByRole("link", { name: "Sign in" })).toBeInTheDocument();
    expect(within(site()).queryByRole("link", { name: "Your profile" })).toBeNull();
  });
});

describe("ProfilePage (req_031)", () => {
  it("TC-031-02 shows avatar, name, email (read-only), member since in UTC+7, role switch and Sign out", async () => {
    mockApi(signedIn({ display_name: "Tawan", email: "tawan@example.test", date_joined: "2026-12-01T18:30:00Z" }));
    renderPage("/profile");

    expect(await screen.findByRole("heading", { level: 1, name: "Tawan" })).toBeInTheDocument();
    expect(screen.getByText("Member since 2 Dec 2026, 01:30")).toBeInTheDocument();
    expect(screen.getByText("tawan@example.test")).toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: /email/i })).toBeNull();
    expect(screen.getByRole("group", { name: "Role" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Edit display name" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
  });

  it("TC-031-03 a guest is sent to the sign-in page and back to /profile", async () => {
    mockApi(GUEST);
    renderPage("/profile");

    const google = await screen.findByRole("link", { name: "Continue with Google" });
    expect(google).toHaveAttribute("href", "/api/v1/auth/google/login/?next=%2Fprofile");
  });

  it("TC-031-05 saving a new display name updates the page and the header without a reload", async () => {
    const fetchMock = mockApi({ ...signedIn({ display_name: "Tawan" }), "PATCH /me/": (body) => ({ body: { ...ME, ...body } }) });
    renderPage("/profile");

    fireEvent.click(await screen.findByRole("button", { name: "Edit display name" }));
    fireEvent.change(screen.getByLabelText("New display name"), { target: { value: "Ploy" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Ploy" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Saved.");
    expect(within(site()).getByRole("link", { name: "Your profile" })).toHaveAttribute("title", "Ploy");
    expect(callsTo(fetchMock, "PATCH", "/me/")).toEqual([{ display_name: "Ploy" }]);
  });

  it("TC-031-05 the API's validation error is shown under the field", async () => {
    mockApi({
      ...signedIn({ display_name: "Tawan" }),
      "PATCH /me/": {
        status: 400,
        body: { error: { code: "VALIDATION_ERROR", message: "Invalid input.", details: { display_name: ["This field may not be blank."] } } },
      },
    });
    renderPage("/profile");
    fireEvent.click(await screen.findByRole("button", { name: "Edit display name" }));
    fireEvent.change(screen.getByLabelText("New display name"), { target: { value: "   " } });

    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByText("This field may not be blank.")).toBeInTheDocument();
    expect(screen.getByLabelText("New display name")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("heading", { level: 1, name: "Tawan" })).toBeInTheDocument();
  });

  it("TC-003-08 the role switch on the Profile page works without a reload", async () => {
    const fetchMock = mockApi({
      ...signedIn({ active_role: "READER" }),
      "POST /me/role/": (body) => ({ body: { ...ME, active_role: body.role } }),
    });
    renderPage("/profile");

    const writer = await screen.findByRole("button", { name: "Writer" });
    expect(writer).toHaveAttribute("aria-pressed", "false");
    expect(within(site()).queryByRole("link", { name: "Dashboard" })).toBeNull();

    fireEvent.click(writer);

    await waitFor(() => expect(writer).toHaveAttribute("aria-pressed", "true"));
    expect(within(site()).getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/me/role/")).toEqual([{ role: "WRITER" }]);
  });

  it("Sign out ends the session and goes Home", async () => {
    const fetchMock = mockApi({ ...signedIn(), ...HOME, "POST /auth/logout/": { status: 204 } });
    renderPage("/profile");

    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    expect(await within(site()).findByRole("link", { name: "Sign in" })).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/auth/logout/")).toHaveLength(1);
  });

  it("TC-031-08 Back returns to the page the user came from", async () => {
    mockApi(signedIn());
    renderPage("/no-such-page"); // any page that is not Home
    fireEvent.click(await within(site()).findByRole("link", { name: "Your profile" }));

    fireEvent.click(await screen.findByRole("button", { name: "← Back" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Not found" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "← Back" })).toBeNull();
  });

  it("TC-031-08 Back goes Home when the Profile page was opened directly", async () => {
    mockApi({ ...signedIn(), ...HOME });
    renderPage("/profile");

    fireEvent.click(await screen.findByRole("button", { name: "← Back" }));

    expect(await screen.findByRole("heading", { name: "Recently updated" })).toBeInTheDocument();
  });
});
