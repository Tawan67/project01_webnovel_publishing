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

describe("NovelFormPage cover (req_011)", () => {
  const owned = (fields = {}) => novelDetail({ id: 12, is_owner: true, ...fields });

  it("uploads a cover and shows the new one", async () => {
    const fetchMock = mockApi({
      ...signedIn(),
      "GET /novels/12/": { body: owned() },
      "PUT /novels/12/cover/": { body: { cover_url: "/media/covers/12-ab12cd34.webp" } },
    });
    renderPage("/novels/12/edit");
    const picker = await screen.findByLabelText("Upload cover");
    const file = new File(["x"], "cover.jpg", { type: "image/jpeg" });

    fireEvent.change(picker, { target: { files: [file] } });

    await waitFor(() => expect(screen.getByAltText("Current cover")).toHaveAttribute("src", "/media/covers/12-ab12cd34.webp"));
    expect(callsTo(fetchMock, "PUT", "/novels/12/cover/")[0].get("file")).toBe(file);
    expect(screen.getByRole("button", { name: "Remove cover" })).toBeInTheDocument();
  });

  it("removes the cover, back to the placeholder", async () => {
    mockApi({
      ...signedIn(),
      "GET /novels/12/": { body: owned({ cover_url: "/media/covers/12-ab12cd34.webp" }) },
      "DELETE /novels/12/cover/": { body: { cover_url: "/static/placeholder-cover.webp" } },
    });
    renderPage("/novels/12/edit");

    fireEvent.click(await screen.findByRole("button", { name: "Remove cover" }));

    await waitFor(() => expect(screen.getByAltText("Current cover")).toHaveAttribute("src", "/static/placeholder-cover.webp"));
    expect(screen.queryByRole("button", { name: "Remove cover" })).toBeNull();
  });

  it("rejects a cover over 2 MB before uploading it", async () => {
    const fetchMock = mockApi({ ...signedIn(), "GET /novels/12/": { body: owned() } });
    renderPage("/novels/12/edit");
    const big = new File([new Uint8Array(2 * 1024 * 1024 + 1)], "big.png", { type: "image/png" });

    fireEvent.change(await screen.findByLabelText("Upload cover"), { target: { files: [big] } });

    expect(await screen.findByText("The image is larger than 2 MB.")).toBeInTheDocument();
    expect(callsTo(fetchMock, "PUT", "/novels/12/cover/")).toEqual([]);
  });
});
