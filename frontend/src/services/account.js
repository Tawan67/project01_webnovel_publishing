import { apiFetch } from "./api.js";

export const getMe = () => apiFetch("/me/");
export const switchRole = (role) => apiFetch("/me/role/", { method: "POST", body: { role } });
export const logout = () => apiFetch("/auth/logout/", { method: "POST" });
export const updateMe = (data) => apiFetch("/me/", { method: "PATCH", body: data }); // req_031
export const getWriter = (id) => apiFetch(`/writers/${id}/`); // req_016
