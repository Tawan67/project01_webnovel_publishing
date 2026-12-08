// Admin dashboard (req_013, req_017, req_020). Every call needs is_admin.
import { apiFetch } from "./api.js";

function query(params) {
  const search = new URLSearchParams(Object.entries(params).filter(([, value]) => value !== "" && value != null));
  return search.size ? `?${search}` : "";
}

export const getAdminUsers = (params = {}) => apiFetch(`/admin/users/${query(params)}`);
export const getBans = (params = {}) => apiFetch(`/admin/bans/${query(params)}`);
/** body: { user_id, scope: "SITE" | "NOVEL", novel_id, reason, duration_days (null = permanent) } */
export const createBan = (body) => apiFetch("/admin/bans/", { method: "POST", body });
export const liftBan = (id) => apiFetch(`/admin/bans/${id}/lift/`, { method: "POST" });

export const getTags = () => apiFetch("/tags/");
export const createTag = (name) => apiFetch("/admin/tags/", { method: "POST", body: { name } });
export const deleteTag = (id) => apiFetch(`/admin/tags/${id}/`, { method: "DELETE" });

/** kind: "novels" | "chapters" */
export const banContent = (kind, id, reason) => apiFetch(`/admin/${kind}/${id}/ban/`, { method: "POST", body: { reason } });
export const deleteContent = (kind, id) => apiFetch(`/admin/${kind}/${id}/`, { method: "DELETE" });
