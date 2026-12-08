import { useState } from "react";
import { useNavigate } from "react-router";
import { useAuth } from "../../hooks/useAuth.js";
import { banContent, deleteContent } from "../../services/admin.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";

/**
 * Admin-only Ban / Delete buttons on a novel or chapter page (req_013). Both hide the content from
 * everyone, so the admin is sent to `after` (a page that still exists).
 * kind: "novels" | "chapters"
 */
export default function AdminContentActions({ kind, item, after }) {
  const { me } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState(null);
  if (!me?.is_admin) return null;
  const what = kind === "novels" ? "novel" : "chapter";

  async function run(action) {
    setError(null);
    try {
      await action();
      navigate(after);
    } catch (err) {
      setError(err);
    }
  }

  function handleBan() {
    const reason = window.prompt(`Ban this ${what} ("${item.title}")? It will be hidden from everyone.\n\nReason (optional):`, "");
    if (reason === null) return;
    run(() => banContent(kind, item.id, reason));
  }

  function handleDelete() {
    if (!window.confirm(`Delete this ${what} ("${item.title}") as an admin? The writer cannot restore it.`)) return;
    run(() => deleteContent(kind, item.id));
  }

  return (
    <section aria-label="Admin actions" className="flex flex-wrap items-center gap-2 rounded-md border border-red-200 bg-red-50 p-2">
      <span className="text-xs font-semibold uppercase text-red-700">Admin</span>
      <Button variant="danger" onClick={handleBan}>Ban {what}</Button>
      <Button variant="danger" onClick={handleDelete}>Delete {what} (admin)</Button>
      <ErrorMessage error={error} />
    </section>
  );
}
