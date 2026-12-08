import { useState } from "react";
import { useApi } from "../../hooks/useApi.js";
import { getAdminUsers } from "../../services/admin.js";
import { banEnd, formatDate } from "../../utils/formatDate.js";
import Button from "../Button.jsx";
import CopyButton from "../CopyButton.jsx";
import PageState from "../PageState.jsx";
import TextField from "../TextField.jsx";
import BanForm from "./BanForm.jsx";

const ROLE_LABELS = { READER: "Reader", WRITER: "Writer" };

/** Users tab (req_017): search, filter, copy an email, ban. */
export default function AdminUsers() {
  const [draft, setDraft] = useState({ q: "", role: "", banned: "" });
  const [filters, setFilters] = useState({ ...draft, page: 1 });
  const [banning, setBanning] = useState(null);
  const { data, error, loading, reload } = useApi(() => getAdminUsers(filters), `admin-users:${JSON.stringify(filters)}`);

  function handleSearch(event) {
    event.preventDefault();
    setFilters({ ...draft, page: 1 });
  }

  return (
    <div className="space-y-4">
      <form role="search" onSubmit={handleSearch} className="flex flex-wrap items-end gap-3">
        <div className="min-w-48 flex-1">
          <TextField label="Email or name" type="search" value={draft.q} onChange={(e) => setDraft({ ...draft, q: e.target.value })} />
        </div>
        <TextField as="select" label="Role" value={draft.role} onChange={(e) => setDraft({ ...draft, role: e.target.value })}>
          <option value="">Any</option>
          <option value="READER">Reader</option>
          <option value="WRITER">Writer</option>
          <option value="ADMIN">Admin</option>
        </TextField>
        <TextField as="select" label="Site ban" value={draft.banned} onChange={(e) => setDraft({ ...draft, banned: e.target.value })}>
          <option value="">Any</option>
          <option value="true">Banned</option>
          <option value="false">Not banned</option>
        </TextField>
        <Button type="submit">Search</Button>
      </form>

      {(loading || error) && <PageState loading={loading} error={error} />}
      {data && data.results.length === 0 && <p className="text-slate-500">No users found.</p>}
      {data && data.results.length > 0 && (
        <ul aria-label="Users" className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
          {data.results.map((user) => (
            <li key={user.id} aria-label={user.email} className="space-y-2 p-3">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                <span className="font-medium text-slate-900">{user.display_name || "(no name)"}</span>
                <span className="flex items-center gap-2 text-sm text-slate-700">
                  {user.email}
                  <CopyButton text={user.email} label={`Copy email ${user.email}`} />
                </span>
                <span className="text-sm text-slate-500">
                  {user.is_admin ? "Admin" : ROLE_LABELS[user.active_role]} · joined {formatDate(user.date_joined)}
                </span>
                {user.active_site_ban && (
                  <span className="text-sm font-medium text-red-700">Banned {banEnd(user.active_site_ban.expires_at)}</span>
                )}
                {!user.is_admin && banning !== user.id && (
                  <Button variant="danger" className="ml-auto" aria-label={`Ban ${user.email}`} onClick={() => setBanning(user.id)}>
                    Ban
                  </Button>
                )}
              </div>
              {banning === user.id && (
                <BanForm user={user} onCancel={() => setBanning(null)} onDone={() => { setBanning(null); reload(); }} />
              )}
            </li>
          ))}
        </ul>
      )}
      {data && (data.previous || data.next) && (
        <div className="flex justify-between">
          <Button variant="secondary" disabled={!data.previous} onClick={() => setFilters({ ...filters, page: filters.page - 1 })}>
            Previous
          </Button>
          <Button variant="secondary" disabled={!data.next} onClick={() => setFilters({ ...filters, page: filters.page + 1 })}>
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
