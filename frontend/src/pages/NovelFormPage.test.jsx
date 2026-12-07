import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { novelDetail } from "../test/fixtures.js";
import { GUEST, callsTo, mockApi, signedIn } from "../test/mockApi.js";
import { renderPage } from "../test/renderPage.jsx";

const fill = (label, value) => fireEvent.change(screen.getByLabelText(label), { target: { value } });

describe("NovelFormPage", () => {
  it("TC-007-06 shows translated fields only after choosing Translated", async () => {
    mockApi(signedIn());
    renderPage("/novels/new");

    const type = await screen.findByLabelText("Type");
    expect(screen.queryByLabelText("Original title")).toBeNull();

    fireEvent.change(type, { target: { value: "TRANSLATED" } });

    expect(screen.getByLabelText("Original title")).toBeInTheDocument();
    expect(screen.getByLabelText("Original language")).toBeInTheDocument();
    expect(screen.getByLabelText("Translator")).toBeInTheDocument();
  });

  it("creates a novel and opens its page", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "POST /novels/": { status: 201, body: novelDetail({ id: 77, title: "My Novel" }) },
      "GET /novels/77/": { body: novelDetail({ id: 77, title: "My Novel" }) },
      "GET /novels/77/chapters/": { body: [] },
    });
    renderPage("/novels/new");

    await screen.findByLabelText("Title");
    fill("Title", "My Novel");
    fill("Author name", "Mira");
    fireEvent.click(screen.getByRole("button", { name: "Create novel" }));

    expect(await screen.findByRole("heading", { level: 1, name: "My Novel" })).toBeInTheDocument();
    const [body] = callsTo(fetchMock, "POST", "/novels/");
    expect(body).toMatchObject({ title: "My Novel", author_name: "Mira", type: "ORIGINAL", tag_ids: [] });
    expect(body).not.toHaveProperty("original_title");
  });

  it("shows the API's field errors next to the fields", async () => {
    mockApi({
      ...signedIn(),
      "POST /novels/": {
        status: 400,
        body: { error: { code: "VALIDATION_ERROR", message: "Invalid input.", details: { title: ["This field is required."] } } },
      },
    });
    renderPage("/novels/new");

    fireEvent.click(await screen.findByRole("button", { name: "Create novel" }));

    await waitFor(() => expect(screen.getByLabelText("Title")).toHaveAttribute("aria-invalid", "true"));
    expect(screen.getByText("This field is required.")).toBeInTheDocument();
  });

  it("asks a guest to sign in", async () => {
    mockApi(GUEST);
    renderPage("/novels/new");

    expect(await screen.findByRole("link", { name: "sign in" })).toHaveAttribute("href", "/signin?next=%2Fnovels%2Fnew");
  });

  it("asks a reader to switch to the Writer role", async () => {
    mockApi(signedIn({ active_role: "READER" }));
    renderPage("/novels/new");

    expect(await screen.findByText(/switch to the writer role/i)).toBeInTheDocument();
    expect(screen.queryByLabelText("Title")).toBeNull();
  });
});
