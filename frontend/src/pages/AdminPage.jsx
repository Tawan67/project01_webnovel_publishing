import { useSearchParams } from "react-router";
import AdminBannedContent from "../components/admin/AdminBannedContent.jsx";
import AdminBans from "../components/admin/AdminBans.jsx";
import AdminReports from "../components/admin/AdminReports.jsx";
import AdminTags from "../components/admin/AdminTags.jsx";
import AdminUsers from "../components/admin/AdminUsers.jsx";
import PageTitle from "../components/PageTitle.jsx";
import RequireAdmin from "../components/RequireAdmin.jsx";

const TABS = [
  { id: "reports", label: "Reports", Panel: AdminReports },
  { id: "users", label: "Users", Panel: AdminUsers },
  { id: "bans", label: "Bans", Panel: AdminBans },
  { id: "banned", label: "Banned", Panel: AdminBannedContent },
  { id: "tags", label: "Tags", Panel: AdminTags },
];

/** /admin (req_017): reports (req_024), users, bans, banned content (Unban) and tags. Ban / Delete buttons are also on the novel / chapter pages. */
export default function AdminPage() {
  const [params, setParams] = useSearchParams();
  const current = TABS.find((tab) => tab.id === params.get("tab")) ?? TABS[0];
  const { Panel } = current;

  return (
    <RequireAdmin>
      <div className="space-y-6">
        <PageTitle size="lg">Admin</PageTitle>
        <div role="tablist" aria-label="Admin sections" className="flex gap-1 overflow-x-auto border-b border-line">
          {TABS.map((tab) => (
            <button key={tab.id} type="button" role="tab" id={`tab-${tab.id}`} aria-selected={tab.id === current.id}
              aria-controls="admin-panel" onClick={() => setParams({ tab: tab.id })}
              className="-mb-px min-h-10 shrink-0 border-b-2 border-transparent px-4 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-600 text-fg-muted hover:text-fg aria-selected:border-brand-600 aria-selected:text-brand-700">
              {tab.label}
            </button>
          ))}
        </div>
        <div role="tabpanel" id="admin-panel" aria-labelledby={`tab-${current.id}`}>
          <Panel key={current.id} />
        </div>
      </div>
    </RequireAdmin>
  );
}
