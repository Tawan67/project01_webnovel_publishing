import { apiFetch } from "./api.js";

/** One visit per visitor per day is recorded by the backend (req_019). Called once when the SPA loads. */
export const recordVisit = () => apiFetch("/stats/visit/", { method: "POST" });
