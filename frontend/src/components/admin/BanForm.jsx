import { useState } from "react";
import { createBan } from "../../services/admin.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";
import TextField from "../TextField.jsx";

/** Ban one user site-wide or from one novel, for some days or permanently (req_013). */
export default function BanForm({ user, onDone, onCancel }) {
  const [scope, setScope] = useState("SITE");
  const [novelId, setNovelId] = useState("");
  const [days, setDays] = useState("7");
  const [permanent, setPermanent] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);
  const fields = error?.details ?? {};

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createBan({
        user_id: user.id,
        scope,
        novel_id: scope === "NOVEL" ? Number(novelId) || null : null,
        reason,
        duration_days: permanent ? null : Number(days),
      });
      onDone();
    } catch (err) {
      setError(err);
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} aria-label={`Ban ${user.display_name || user.email}`}
      className="space-y-3 rounded-md border border-red-200 bg-red-50 p-3">
      <ErrorMessage error={error} />
      <TextField as="select" label="Scope" value={scope} onChange={(e) => setScope(e.target.value)}>
        <option value="SITE">Whole site (signs the user out)</option>
        <option value="NOVEL">One novel</option>
      </TextField>
      {scope === "NOVEL" && (
        <TextField label="Novel ID" inputMode="numeric" required value={novelId}
          onChange={(e) => setNovelId(e.target.value)} error={fields.novel_id} />
      )}
      <div className="flex flex-wrap items-end gap-4">
        <TextField label="Days" type="number" min="1" max="36500" required={!permanent} disabled={permanent}
          value={days} onChange={(e) => setDays(e.target.value)} error={fields.duration_days} />
        <label className="flex items-center gap-2 pb-2 text-sm text-slate-700">
          <input type="checkbox" checked={permanent} onChange={(e) => setPermanent(e.target.checked)} />
          Permanent
        </label>
      </div>
      <TextField label="Reason" maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)}
        error={fields.reason} />
      <div className="flex gap-2">
        <Button type="submit" variant="danger" disabled={saving}>Ban user</Button>
        <Button variant="secondary" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
