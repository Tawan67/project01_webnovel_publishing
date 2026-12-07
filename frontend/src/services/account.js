import { apiFetch } from "./api.js";

export const getMe = () => apiFetch("/me/");
export const switchRole = (role) => apiFetch("/me/role/", { method: "POST", body: { role } });
export const logout = () => apiFetch("/auth/logout/", { method: "POST" });
