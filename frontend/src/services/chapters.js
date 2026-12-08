import { apiFetch } from "./api.js";

export const getChapter = (id) => apiFetch(`/chapters/${id}/`);
export const previewChapter = (data) => apiFetch("/chapters/preview/", { method: "POST", body: data });
export const createChapter = (novelId, data) =>
  apiFetch(`/novels/${novelId}/chapters/`, { method: "POST", body: { ...data, schedule: { mode: "NOW" } } });
export const updateChapter = (id, data) => apiFetch(`/chapters/${id}/`, { method: "PATCH", body: data });
export const deleteChapter = (id) => apiFetch(`/chapters/${id}/`, { method: "DELETE" });
export const restoreChapter = (id) => apiFetch(`/chapters/${id}/restore/`, { method: "POST" }); // req_029

export function uploadImage(file) {
  const form = new FormData();
  form.append("file", file);
  return apiFetch("/images/", { method: "POST", body: form });
}

// Mode 2 upload batches (req_005)
export function createBatch(novelId, files) {
  const form = new FormData();
  for (const file of files) form.append("files", file);
  return apiFetch(`/novels/${novelId}/batches/`, { method: "POST", body: form });
}
export const getBatch = (id) => apiFetch(`/batches/${id}/`);
export const reorderBatch = (id, sortMode, chapterIds) =>
  apiFetch(`/batches/${id}/`, {
    method: "PATCH",
    body: sortMode === "MANUAL" ? { sort_mode: sortMode, chapter_ids: chapterIds } : { sort_mode: sortMode },
  });
export const updateBatchChapter = (batchId, chapterId, data) =>
  apiFetch(`/batches/${batchId}/chapters/${chapterId}/`, { method: "PATCH", body: data });
export const confirmBatch = (id) => apiFetch(`/batches/${id}/confirm/`, { method: "POST", body: { schedule: { mode: "NOW" } } });
export const cancelBatch = (id) => apiFetch(`/batches/${id}/`, { method: "DELETE" });
