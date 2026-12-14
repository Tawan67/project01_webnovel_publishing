import { useState } from "react";
import { useAction } from "../../hooks/useAction.js";
import { useApi } from "../../hooks/useApi.js";
import { getBannedContent, unbanContent } from "../../services/admin.js";
import { formatDate } from "../../utils/formatDate.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";
import PageState from "../PageState.jsx";
import Panel from "../Panel.jsx";

const TYPES = [["NOVEL", "Novels"], ["CHAPTER", "Chapters"]];

/**
 * Banned tab (req_013, req_024): banned novels / chapters with an Unban button. Banned content is 404
 * for admins too, so this list is the way to bring it back.
 */
export default function AdminBannedContent() {
  const [type, setType] = useState("NOVEL");
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useApi(() => getBannedContent({ type, page }), `banned:${type}:${page}`);
  const { run, error: unbanError } = useAction();

  async function handleUnban(item) {
    if (!window.confirm(`Unban "${item.title}"? Readers will see it again.`)) return;
    if (await run(() => unbanContent(item.type === "NOVEL" ? "novels" : "chapters", item.id))) reload();
  }

  return (
    <div className="space-y-4">
      <div role="group" aria-label="Show" className="flex flex-wrap gap-2">
        {TYPES.map(([value, label]) => (
          <Button key={value} variant={type === value ? "primary" : "secondary"} aria-pressed={type === value}
            onClick={() => { setType(value); setPage(1); }}>
            {label}
          </Button>
        ))}
      </div>
      <ErrorMessage error={unbanError} />
      {(loading || error) && <PageState loading={loading} error={error} />}
      {data && data.results.length === 0 && (
        <p className="text-fg-subtle">No banned {type === "NOVEL" ? "novels" : "chapters"}.</p>
      )}
      {data && data.results.length > 0 && (
        <>
          <Panel as="ul" divided aria-label={type === "NOVEL" ? "Banned novels" : "Banned chapters"}>
            {data.results.map((item) => (
              <li key={item.id} aria-label={item.title} className="flex flex-wrap items-center gap-x-4 gap-y-1 p-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-fg">{item.title}</p>
                  <p className="text-sm text-fg-subtle">
                    {item.novel && <>In {item.novel.title} · </>}
                    By {item.writer.display_name} · Changed <time dateTime={item.updated_at}>{formatDate(item.updated_at)}</time>
                  </p>
                </div>
                <Button variant="secondary" aria-label={`Unban ${item.title}`} onClick={() => handleUnban(item)}>
                  Unban
                </Button>
              </li>
            ))}
          </Panel>
          {(data.previous || data.next) && (
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="secondary" disabled={!data.previous} onClick={() => setPage(page - 1)}>Previous</Button>
              <span className="text-sm text-fg-subtle">Page {page}</span>
              <Button variant="secondary" disabled={!data.next} onClick={() => setPage(page + 1)}>Next</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
