import { apiFetch } from "./api.js";

export const getHome = () => apiFetch("/home/");
export const getNovel = (id) => apiFetch(`/novels/${id}/`);
export const getNovelChapters = (id) => apiFetch(`/novels/${id}/chapters/`);
export const createNovel = (data) => apiFetch("/novels/", { method: "POST", body: data });
export const updateNovel = (id, data) => apiFetch(`/novels/${id}/`, { method: "PATCH", body: data });
export const deleteNovel = (id) => apiFetch(`/novels/${id}/`, { method: "DELETE" });
export const getMyNovels = () => apiFetch("/me/novels/");
// Restore within 3 days of deleting (req_029)
export const getDeletedNovels = () => apiFetch("/me/novels/?deleted=true");
export const restoreNovel = (id) => apiFetch(`/novels/${id}/restore/`, { method: "POST" });
export const getDeletedChapters = (novelId) => apiFetch(`/novels/${novelId}/chapters/?include=deleted`);

export function uploadCover(id, file) {
  const form = new FormData();
  form.append("file", file);
  return apiFetch(`/novels/${id}/cover/`, { method: "PUT", body: form });
}
export const removeCover = (id) => apiFetch(`/novels/${id}/cover/`, { method: "DELETE" });
