import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const ADMIN = signedIn({ id: 1, display_name: "Boss", is_admin: true, active_role: "READER" });
const page = (results) => ({ body: { count: results.length, next: null, previous: null, results } });
const user = (fields = {}) => ({
  id: 21, email: "spam@gmail.com", display_name: "Spammer", active_role: "READER", is_admin: false,
  date_joined: "2026-12-01T03:00:00Z", active_site_ban: null, ...fields,
});
const ban = (fields = {}) => ({
  id: 9, user: { id: 21, display_name: "Spammer", avatar_url: "" }, user_email: "spam@gmail.com", scope: "SITE",
  novel: null, reason: "Spam", created_by: null, created_at: "2026-12-07T15:20:00Z",
  expires_at: "2026-12-14T15:20:00Z", lifted_at: null, is_active: true, ...fields,
});

afterEach(() => vi.restoreAllMocks());

describe("AdminPage (req_017)", () => {
  it("TC-017-07 a non-admin sees 'Not allowed' and no Admin link", async () => {
    const fetchMock = mockApi({ ...signedIn() });
    renderPage("/admin");

    expect(await screen.findByRole("heading", { name: "Not allowed" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Admin" })).toBeNull();
    expect(fetchMock.mock.calls.some(([url]) => url.includes("/admin/"))).toBe(false);
  });

  it("TC-017-07 a guest is asked to sign in", async () => {
    mockApi({ ...GUEST });
    renderPage("/admin");

    expect(await screen.findByRole("link", { name: "sign in" })).toHaveAttribute("href", "/signin?next=%2Fadmin");
  });

  it("TC-017-05 lists users and copies an email", async () => {
    const writeText = vi.fn().mockResolvedValue();
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } });
    mockApi({
      ...ADMIN,
      "GET /admin/users/?page=1": page([
        user(),
        user({ id: 5, email: "tawan@gmail.com", display_name: "Tawan", active_role: "WRITER",
          active_site_ban: { id: 3, reason: "", expires_at: null } }),
      ]),
    });
    renderPage("/admin");

    expect(await screen.findByRole("link", { name: "Admin" })).toHaveAttribute("href", "/admin");
    const row = await screen.findByRole("listitem", { name: "tawan@gmail.com" });
    expect(within(row).getByText("Banned permanently")).toBeInTheDocument();
    fireEvent.click(within(row).getByRole("button", { name: "Copy email tawan@gmail.com" }));

    expect(writeText).toHaveBeenCalledWith("tawan@gmail.com");
    expect(await within(row).findByText("Copied")).toBeInTheDocument();
  });

  it("TC-017-04 searches users with the filters", async () => {
    const fetchMock = mockApi({
      ...ADMIN,
      "GET /admin/users/?page=1": page([user()]),
      "GET /admin/users/?q=taw&role=WRITER&banned=false&page=1": page([]),
    });
    renderPage("/admin");
    await screen.findByRole("listitem", { name: "spam@gmail.com" });

    const search = screen.getByRole("search", { name: "Search users" });
    fireEvent.change(within(search).getByLabelText("Email or name"), { target: { value: "taw" } });
    fireEvent.change(within(search).getByLabelText("Role"), { target: { value: "WRITER" } });
    fireEvent.change(within(search).getByLabelText("Site ban"), { target: { value: "false" } });
    fireEvent.click(within(search).getByRole("button", { name: "Search" }));

    expect(await screen.findByText("No users found.")).toBeInTheDocument();
    expect(callsTo(fetchMock, "GET", "/admin/users/?q=taw&role=WRITER&banned=false&page=1")).toHaveLength(1);
  });

  it("TC-017-09 bans a user from one novel for 30 days", async () => {
    let banned = false;
    const fetchMock = mockApi({
      ...ADMIN,
      "GET /admin/users/?page=1": () => page([user(banned ? { active_site_ban: null } : {})]),
      "POST /admin/bans/": () => {
        banned = true;
        return { status: 201, body: ban({ scope: "NOVEL", novel: { id: 12, title: "Dark Magic Academy" } }) };
      },
    });
    renderPage("/admin");

    fireEvent.click(await screen.findByRole("button", { name: "Ban spam@gmail.com" }));
    const form = screen.getByRole("form", { name: "Ban Spammer" });
    fireEvent.change(within(form).getByLabelText("Scope"), { target: { value: "NOVEL" } });
    fireEvent.change(within(form).getByLabelText("Novel ID"), { target: { value: "12" } });
    fireEvent.change(within(form).getByLabelText("Days"), { target: { value: "30" } });
    fireEvent.change(within(form).getByLabelText("Reason"), { target: { value: "Rude" } });
    fireEvent.click(within(form).getByRole("button", { name: "Ban user" }));

    await waitFor(() => expect(screen.queryByRole("form", { name: "Ban Spammer" })).toBeNull());
    expect(callsTo(fetchMock, "POST", "/admin/bans/")).toEqual([
      { user_id: 21, scope: "NOVEL", novel_id: 12, reason: "Rude", duration_days: 30 },
    ]);
  });

  it("does not offer a Ban button for admins", async () => {
    mockApi({ ...ADMIN, "GET /admin/users/?page=1": page([user({ is_admin: true, email: "boss@example.com" })]) });
    renderPage("/admin");

    const row = await screen.findByRole("listitem", { name: "boss@example.com" });
    expect(within(row).queryByRole("button", { name: /^Ban/ })).toBeNull();
  });

  it("TC-017-09 shows active bans and lifts one", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    let lifted = false;
    const fetchMock = mockApi({
      ...ADMIN,
      "GET /admin/bans/?active=true": () => page(lifted ? [] : [ban()]),
      "POST /admin/bans/9/lift/": () => {
        lifted = true;
        return { body: ban({ is_active: false }) };
      },
    });
    renderPage("/admin?tab=bans");

    const row = await screen.findByRole("listitem", { name: "Ban on spam@gmail.com" });
    expect(within(row).getByText(/Whole site · until 14 Dec 2026, 22:20/)).toBeInTheDocument();
    fireEvent.click(within(row).getByRole("button", { name: "Lift ban on spam@gmail.com" }));

    expect(await screen.findByText("No active bans.")).toBeInTheDocument();
    expect(callsTo(fetchMock, "POST", "/admin/bans/9/lift/")).toHaveLength(1);
  });

  it("TC-020-02 adds a tag and shows a duplicate-name error", async () => {
    let tags = [{ id: 1, name: "comedy", slug: "comedy" }];
    const fetchMock = mockApi({
      ...ADMIN,
      "GET /tags/": () => ({ body: tags }),
      "POST /admin/tags/": ({ name }) => {
        if (name === "comedy") {
          return { status: 400, body: { error: { code: "VALIDATION_ERROR", message: "Invalid input.",
            details: { name: ["A tag with this name already exists."] } } } };
        }
        tags = [...tags, { id: 2, name, slug: name }];
        return { status: 201, body: tags[1] };
      },
    });
    renderPage("/admin?tab=tags");
    await screen.findByRole("list", { name: "Tags" });

    fireEvent.change(screen.getByLabelText("New tag"), { target: { value: "comedy" } });
    fireEvent.click(screen.getByRole("button", { name: "Add tag" }));
    expect(await screen.findByText("A tag with this name already exists.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("New tag"), { target: { value: "fantasy" } });
    fireEvent.click(screen.getByRole("button", { name: "Add tag" }));
    await waitFor(() => expect(within(screen.getByRole("list", { name: "Tags" })).getByText("fantasy")).toBeInTheDocument());
    expect(screen.getByLabelText("New tag")).toHaveValue("");
    expect(callsTo(fetchMock, "POST", "/admin/tags/")).toEqual([{ name: "comedy" }, { name: "fantasy" }]);
  });

  it("TC-020-03 deletes a tag after confirming", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true);
    let tags = [{ id: 1, name: "comedy", slug: "comedy" }];
    mockApi({
      ...ADMIN,
      "GET /tags/": () => ({ body: tags }),
      "DELETE /admin/tags/1/": () => {
        tags = [];
        return { status: 204 };
      },
    });
    renderPage("/admin?tab=tags");

    fireEvent.click(await screen.findByRole("button", { name: "Delete tag comedy" }));

    await waitFor(() => expect(screen.queryByText("comedy")).toBeNull());
    expect(confirm.mock.calls[0][0]).toMatch(/removed from every novel/);
  });
});
