import { apiFetch } from "./api.js";

// Likes and comments (req_012). Deleting a comment is req_018.
export const likeNovel = (novelId) => apiFetch(`/novels/${novelId}/like/`, { method: "PUT" });
export const unlikeNovel = (novelId) => apiFetch(`/novels/${novelId}/like/`, { method: "DELETE" });
export const getComments = (chapterId, page = 1) =>
  apiFetch(`/chapters/${chapterId}/comments/${page > 1 ? `?page=${page}` : ""}`);
export const postComment = (chapterId, body) =>
  apiFetch(`/chapters/${chapterId}/comments/`, { method: "POST", body: { body } });
export const deleteComment = (id) => apiFetch(`/comments/${id}/`, { method: "DELETE" });
export const updateComment = (id, body) => apiFetch(`/comments/${id}/`, { method: "PATCH", body: { body } }); // req_018
export const getMyLikes = (page = 1) => apiFetch(`/me/likes/${page > 1 ? `?page=${page}` : ""}`); // req_021
/** Report a novel / chapter / comment to the admins (req_024). targetType: "NOVEL" | "CHAPTER" | "COMMENT" */
export const reportContent = (targetType, targetId, reason) =>
  apiFetch("/reports/", { method: "POST", body: { target_type: targetType, target_id: targetId, reason } });
