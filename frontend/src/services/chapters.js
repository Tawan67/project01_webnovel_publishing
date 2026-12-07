import { apiFetch } from "./api.js";

export const getChapter = (id) => apiFetch(`/chapters/${id}/`);
export const previewChapter = (data) => apiFetch("/chapters/preview/", { method: "POST", body: data });
export const createChapter = (novelId, data) =>
  apiFetch(`/novels/${novelId}/chapters/`, { method: "POST", body: { ...data, schedule: { mode: "NOW" } } });
export const updateChapter = (id, data) => apiFetch(`/chapters/${id}/`, { method: "PATCH", body: data });
export const deleteChapter = (id) => apiFetch(`/chapters/${id}/`, { method: "DELETE" });
