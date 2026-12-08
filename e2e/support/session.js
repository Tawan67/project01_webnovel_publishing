import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import path from "node:path";

// Google sign-in is mocked: the backend's `e2e_login` command creates an @e2e.test user and a session
// (only @e2e.test addresses are accepted). Runs `docker compose exec` from the repository root.
const REPO_ROOT = path.resolve(import.meta.dirname, "..", "..");

function manage(...args) {
  return execFileSync("docker", ["compose", "exec", "-T", "backend", "python", "manage.py", ...args], {
    cwd: REPO_ROOT,
    encoding: "utf8",
  }).trim();
}

/** Signs a new throwaway user (or admin, with `admin: true`) into the browser context. Returns { email }. */
export async function signIn(context, baseURL, { role = "READER", name = "E2E User", admin = false } = {}) {
  const email = `${admin ? "admin" : role.toLowerCase()}-${randomUUID().slice(0, 8)}@e2e.test`;
  const flags = admin ? ["--admin"] : [];
  const sessionKey = manage("e2e_login", "--email", email, "--role", role, "--name", name, ...flags).split("\n").pop();
  await context.addCookies([{ name: "sessionid", value: sessionKey, url: baseURL, httpOnly: true, sameSite: "Lax" }]);
  return { email };
}

export function cleanupTestData() {
  return manage("e2e_login", "--cleanup");
}

/** JSON API calls with the context's cookies + CSRF token, for test setup. */
export async function api(context, baseURL) {
  await context.request.get("/api/v1/auth/csrf/");
  const csrf = (await context.cookies(baseURL)).find((c) => c.name === "csrftoken").value;
  // `body` is JSON, or { multipart: { field: { name, mimeType, buffer } } } for file uploads.
  const call = async (method, url, body) => {
    const response = await context.request.fetch(url, {
      method,
      ...(body?.multipart ? { multipart: body.multipart } : { data: body }),
      headers: { "X-CSRFToken": csrf, Referer: `${baseURL}/`, Origin: baseURL },
    });
    if (!response.ok()) throw new Error(`${method} ${url} → ${response.status()} ${await response.text()}`);
    return response.status() === 204 ? null : response.json();
  };
  return {
    me: () => call("GET", "/api/v1/me/"),
    /** Admin only: POST /admin/bans/ (req_013). */
    ban: (body) => call("POST", "/api/v1/admin/bans/", body),
    createNovel: (fields = {}) =>
      call("POST", "/api/v1/novels/", {
        title: `E2E novel ${randomUUID().slice(0, 6)}`, author_name: "E2E Author", type: "ORIGINAL",
        status: "ONGOING", rating: "GENERAL", synopsis: "Written by an E2E test.", tag_ids: [], ...fields,
      }),
    addChapter: (novelId, title, contentHtml = `<p>${title} text.</p>`) =>
      call("POST", `/api/v1/novels/${novelId}/chapters/`, { title, content_html: contentHtml }),
    /** POST /images/ with a PNG buffer → { id, url, width, height, size_bytes } (req_010). */
    uploadImage: (buffer, name = "image.png") =>
      call("POST", "/api/v1/images/", { multipart: { file: { name, mimeType: "image/png", buffer } } }),
  };
}
