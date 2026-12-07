import { apiFetch } from "./api.js";

export const getHome = () => apiFetch("/home/");
export const getNovel = (id) => apiFetch(`/novels/${id}/`);
export const getNovelChapters = (id) => apiFetch(`/novels/${id}/chapters/`);
export const createNovel = (data) => apiFetch("/novels/", { method: "POST", body: data });
export const updateNovel = (id, data) => apiFetch(`/novels/${id}/`, { method: "PATCH", body: data });
export const deleteNovel = (id) => apiFetch(`/novels/${id}/`, { method: "DELETE" });
