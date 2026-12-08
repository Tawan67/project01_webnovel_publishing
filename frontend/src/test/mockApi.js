import { vi } from "vitest";

/**
 * Replaces fetch with fixed answers for /api/v1/ calls (unit tests never hit the backend).
 * routes: { "GET /me/": { status: 200, body: {...} }, "POST /chapters/preview/": (body) => ({ ... }) }
 * Unknown routes fail the test. Returns the vi.fn so tests can inspect calls.
 * Route functions get the parsed JSON body, or the FormData itself for file uploads.
 */
export function mockApi(routes) {
  const fetchMock = vi.fn(async (url, options = {}) => {
    const method = options.method || "GET";
    const path = url.replace(/^\/api\/v1/, "");
    const key = `${method} ${path}`;
    if (path === "/auth/csrf/") {
      document.cookie = "csrftoken=test-token";
      return new Response(null, { status: 204 });
    }
    if (!(key in routes)) throw new Error(`Unexpected API call: ${key}`);
    const route = routes[key];
    const { status = 200, body = null } =
      typeof route === "function" ? route(parseBody(options.body)) : route;
    return new Response(status === 204 ? null : JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export const GUEST = { "GET /me/": { status: 401, body: { error: { code: "NOT_AUTHENTICATED" } } } };

export function signedIn(fields = {}) {
  return {
    "GET /me/": {
      body: {
        id: 5, email: "writer@example.test", display_name: "Tawan", avatar_url: "", active_role: "WRITER",
        is_admin: false, theme: "SYSTEM", age_confirmed: false, date_joined: "2026-12-01T03:00:00Z", ...fields,
      },
    },
  };
}

function parseBody(body) {
  if (body instanceof FormData) return body;
  return body ? JSON.parse(body) : undefined;
}

/** Calls made to `METHOD path`, with parsed JSON bodies (FormData bodies as they are). */
export function callsTo(fetchMock, method, path) {
  return fetchMock.mock.calls
    .filter(([url, options = {}]) => url === `/api/v1${path}` && (options.method || "GET") === method)
    .map(([, options = {}]) => parseBody(options.body));
}
