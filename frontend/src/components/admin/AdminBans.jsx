import { useState } from "react";
import { useApi } from "../../hooks/useApi.js";
import { getBans, liftBan } from "../../services/admin.js";
import { banEnd } from "../../utils/formatDate.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";
import PageState from "../PageState.jsx";

/** Bans tab (req_013): active bans with a Lift button. */
export default function AdminBans() {
  const { data, error, loading, reload } = useApi(() => getBans({ active: "true" }), "admin-bans");
  const [liftError, setLiftError] = useState(null);

  async function handleLift(ban) {
    if (!window.confirm(`Lift the ban on ${ban.user_email}?`)) return;
    setLiftError(null);
    try {
      await liftBan(ban.id);
      reload();
    } catch (err) {
      setLiftError(err);
    }
  }

  if (loading || error) return <PageState loading={loading} error={error} />;
  if (data.results.length === 0) return <p className="text-slate-500">No active bans.</p>;
  return (
    <div className="space-y-3">
      <ErrorMessage error={liftError} />
      <ul aria-label="Active bans" className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
        {data.results.map((ban) => (
          <li key={ban.id} aria-label={`Ban on ${ban.user_email}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 p-3">
            <span className="font-medium text-slate-900">{ban.user_email}</span>
            <span className="text-sm text-slate-700">
              {ban.scope === "SITE" ? "Whole site" : `Novel: ${ban.novel.title}`} · {banEnd(ban.expires_at)}
            </span>
            {ban.reason && <span className="text-sm text-slate-500">“{ban.reason}”</span>}
            <Button variant="secondary" className="ml-auto" aria-label={`Lift ban on ${ban.user_email}`}
              onClick={() => handleLift(ban)}>
              Lift
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}
