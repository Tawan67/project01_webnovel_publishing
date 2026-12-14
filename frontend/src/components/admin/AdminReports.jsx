import { useState } from "react";
import { Link } from "react-router";
import { useAction } from "../../hooks/useAction.js";
import { useApi } from "../../hooks/useApi.js";
import { banContent, deleteContent, getReports, resolveReport, unbanContent } from "../../services/admin.js";
import { deleteComment } from "../../services/social.js";
import { formatDate } from "../../utils/formatDate.js";
import Button from "../Button.jsx";
import { linkClasses } from "../buttonClasses.js";
import ErrorMessage from "../ErrorMessage.jsx";
import PageState from "../PageState.jsx";
import Panel from "../Panel.jsx";
import TextField from "../TextField.jsx";

const STATUSES = [["OPEN", "Open"], ["RESOLVED", "Resolved"], ["DISMISSED", "Dismissed"], ["", "All"]];
const TYPES = [["", "All"], ["NOVEL", "Novels"], ["CHAPTER", "Chapters"], ["COMMENT", "Comments"]];
const KIND = { NOVEL: "novels", CHAPTER: "chapters" };

/** Where the reported content can be opened, while readers can still see it. */
function targetPath(report) {
  const { novel_id: novelId, chapter_id: chapterId } = report.target_link;
  if (report.target_state !== "ACTIVE") return null;
  if (chapterId) return `/chapters/${chapterId}`;
  return novelId ? `/novels/${novelId}` : null;
}

function ReportRow({ report, onChanged }) {
  const { run, busy, error } = useAction();
  const path = targetPath(report);
  const kind = KIND[report.target_type];
  const name = report.target_type.toLowerCase();

  async function act(fn) {
    if (await run(fn)) onChanged();
  }

  function handleBan() {
    const reason = window.prompt(`Ban this ${name}? It will be hidden from everyone.\n\nReason (optional):`, report.reason);
    if (reason !== null) act(() => banContent(kind, report.target_id, reason));
  }

  function handleDelete() {
    if (!window.confirm(`Delete this ${name} as an admin?`)) return;
    act(() => (report.target_type === "COMMENT" ? deleteComment(report.target_id) : deleteContent(kind, report.target_id)));
  }

  return (
    <li aria-label={`Report ${report.id}`} className="space-y-2 p-3">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
        <span className="rounded bg-surface-strong px-2 py-0.5 text-xs font-semibold text-fg-body">{report.target_type}</span>
        {path ? <Link to={path} className={linkClasses()}>{report.target_preview}</Link>
          : <span className="text-fg-body">{report.target_preview}</span>}
        <span className={report.target_state === "ACTIVE" ? "text-fg-subtle" : "font-semibold text-danger-700"}>
          {report.target_state}
        </span>
      </div>
      <p className="text-sm text-fg-soft">“{report.reason}”</p>
      <p className="text-xs text-fg-subtle">
        By {report.reporter.display_name} · <time dateTime={report.created_at}>{formatDate(report.created_at)}</time> ·{" "}
        {report.status === "OPEN" ? "Open" : `${report.status === "RESOLVED" ? "Resolved" : "Dismissed"} ${formatDate(report.resolved_at)}`}
      </p>
      <div className="flex flex-wrap gap-2">
        {report.status === "OPEN" && (
          <>
            <Button disabled={busy} onClick={() => act(() => resolveReport(report.id, "RESOLVED"))}>Resolve</Button>
            <Button variant="secondary" disabled={busy} onClick={() => act(() => resolveReport(report.id, "DISMISSED"))}>
              Dismiss
            </Button>
          </>
        )}
        {kind && report.target_state === "ACTIVE" && (
          <Button variant="danger" disabled={busy} onClick={handleBan}>Ban {name}</Button>
        )}
        {kind && report.target_state === "BANNED" && (
          <Button variant="secondary" disabled={busy} onClick={() => act(() => unbanContent(kind, report.target_id))}>
            Unban {name}
          </Button>
        )}
        {report.target_state !== "DELETED" && (
          <Button variant="danger" disabled={busy} onClick={handleDelete}>Delete {name}</Button>
        )}
      </div>
      <ErrorMessage error={error} />
    </li>
  );
}

/** Reports tab (req_024): what users reported, newest first; resolve / dismiss and act on the content. */
export default function AdminReports() {
  const [filters, setFilters] = useState({ status: "OPEN", target_type: "", page: 1 });
  const { data, error, loading, reload } = useApi(() => getReports(filters), `reports:${JSON.stringify(filters)}`);

  function setFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value, page: 1 }));
  }

  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2 sm:max-w-md">
        <TextField as="select" label="Status" value={filters.status} onChange={(e) => setFilter("status", e.target.value)}>
          {STATUSES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </TextField>
        <TextField as="select" label="Type" value={filters.target_type} onChange={(e) => setFilter("target_type", e.target.value)}>
          {TYPES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </TextField>
      </div>
      {(loading || error) && <PageState loading={loading} error={error} />}
      {data && data.results.length === 0 && <p className="text-fg-subtle">No reports.</p>}
      {data && data.results.length > 0 && (
        <>
          <Panel as="ul" divided aria-label="Reports">
            {data.results.map((report) => <ReportRow key={report.id} report={report} onChanged={reload} />)}
          </Panel>
          {(data.previous || data.next) && (
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="secondary" disabled={!data.previous}
                onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}>Previous</Button>
              <span className="text-sm text-fg-subtle">Page {filters.page}</span>
              <Button variant="secondary" disabled={!data.next}
                onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}>Next</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
