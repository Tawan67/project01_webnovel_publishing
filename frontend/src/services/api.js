// Thin wrapper around fetch for /api/v1/ (session cookie + CSRF, error format from API_SPEC.md).

const BASE = "/api/v1";
/** Window event fired when any response says the account is site-banned (req_013); AuthProvider handles it. */
export const ACCOUNT_BANNED_EVENT = "account-banned";
const UNSAFE = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiError extends Error {
  constructor(status, error) {
    super(error?.message || `Request failed (${status})`);
    this.status = status;
    this.code = error?.code || "UNKNOWN";
    this.details = error?.details || {};
  }
}

function readCookie(name) {
  const match = document.cookie.split("; ").find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

async function csrfToken() {
  let token = readCookie("csrftoken");
  if (!token) {
    await fetch(`${BASE}/auth/csrf/`, { credentials: "same-origin" });
    token = readCookie("csrftoken");
  }
  return token;
}

/** `body` is sent as JSON, or as multipart/form-data when it is a FormData (file uploads). */
export async function apiFetch(path, { method = "GET", body } = {}) {
  const isForm = body instanceof FormData;
  const headers = { Accept: "application/json" };
  if (body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  if (UNSAFE.has(method)) headers["X-CSRFToken"] = await csrfToken();

  const response = await fetch(`${BASE}${path}`, {
    method,
    headers,
    credentials: "same-origin",
    body: body === undefined || isForm ? body : JSON.stringify(body),
  });

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new ApiError(response.status, data?.error);
    // Any request can be the first to hit the ban (the backend then ends the session), not only /me/.
    if (error.code === "ACCOUNT_BANNED") {
      window.dispatchEvent(new CustomEvent(ACCOUNT_BANNED_EVENT, { detail: error.details }));
    }
    throw error;
  }
  return data;
}

/** URL for the browser to navigate to (not fetch): Google sign-in, then back to `next`. */
export function googleSignInUrl(next = "/") {
  return `${BASE}/auth/google/login/?next=${encodeURIComponent(next)}`;
}
