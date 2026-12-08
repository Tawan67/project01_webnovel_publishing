import { useNavigate } from "react-router";
import { useAction } from "../../hooks/useAction.js";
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
  const { run: runAction, busy, error } = useAction();
  if (!me?.is_admin) return null;
  const what = kind === "novels" ? "novel" : "chapter";

  async function run(action) {
    if (await runAction(action)) navigate(after);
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
    <section aria-label="Admin actions" className="flex flex-wrap items-center gap-2 rounded-md border border-danger-200 bg-danger-50 p-2">
      <span className="text-xs font-semibold uppercase text-danger-700">Admin</span>
      <Button variant="danger" disabled={busy} onClick={handleBan}>Ban {what}</Button>
      <Button variant="danger" disabled={busy} onClick={handleDelete}>Delete {what} (admin)</Button>
      <ErrorMessage error={error} />
    </section>
  );
}
