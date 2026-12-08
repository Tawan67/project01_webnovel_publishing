import { useState } from "react";
import { formatDate } from "../utils/formatDate.js";
import Button from "./Button.jsx";
import ErrorMessage from "./ErrorMessage.jsx";

/**
 * Deleted novels or chapters the owner can still restore (req_029). Renders nothing when the list is empty.
 * items: [{ id, title, deleted_at, restore_until }]; onRestore(item) calls the API and resolves when done.
 */
export default function RestoreList({ title, label, items, onRestore }) {
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);
  if (!items?.length) return null;

  async function handleRestore(item) {
    setBusyId(item.id);
    setError(null);
    try {
      await onRestore(item);
    } catch (err) {
      setError(err);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section aria-label={label} className="space-y-2 rounded-lg border border-amber-200 bg-amber-50 p-4">
      <h2 className="font-semibold text-slate-900">{title}</h2>
      <ErrorMessage error={error} />
      <ul className="divide-y divide-amber-200">
        {items.map((item) => (
          <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <div className="min-w-0">
              <p className="font-medium text-slate-900">{item.title}</p>
              <p className="text-xs text-slate-600">
                Deleted {formatDate(item.deleted_at)} · can be restored until {formatDate(item.restore_until)}
              </p>
            </div>
            <Button variant="secondary" aria-label={`Restore ${item.title}`} disabled={busyId === item.id}
              onClick={() => handleRestore(item)}>
              Restore
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}
