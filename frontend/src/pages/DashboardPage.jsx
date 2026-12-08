import { Link } from "react-router";
import { buttonClasses } from "../components/buttonClasses.js";
import PageState from "../components/PageState.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import RestoreList from "../components/RestoreList.jsx";
import { useApi } from "../hooks/useApi.js";
import { getDeletedNovels, getMyNovels, restoreNovel } from "../services/novels.js";
import { formatDate } from "../utils/formatDate.js";

/** Writer dashboard (req_017, Phase 2 part): my novels, create novel, add / upload chapters. */
function Dashboard() {
  const { data, error, loading, reload } = useApi(getMyNovels, "my-novels");
  const deleted = useApi(getDeletedNovels, "my-deleted-novels");

  async function handleRestore(novel) {
    await restoreNovel(novel.id);
    reload();
    deleted.reload();
  }

  return (
    <section aria-labelledby="dashboard-heading" className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 id="dashboard-heading" className="text-2xl font-bold text-slate-900">Writer dashboard</h1>
        <Link to="/novels/new" className={`ml-auto ${buttonClasses()}`}>Create novel</Link>
      </div>
      <RestoreList
        title="Recently deleted"
        label="Recently deleted novels"
        items={deleted.data?.results}
        onRestore={handleRestore}
      />
      {loading || error ? (
        <PageState loading={loading} error={error} />
      ) : data.results.length === 0 ? (
        <p className="text-slate-500">You have no novels yet.</p>
      ) : (
        <ul className="space-y-3" aria-label="My novels">
          {data.results.map((novel) => (
            <li key={novel.id} className="flex gap-4 rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
              <img src={novel.cover_url} alt="" className="aspect-[2/3] w-16 flex-none self-start rounded object-cover" />
              <div className="min-w-0 flex-1 space-y-2">
                <h2 className="font-semibold text-slate-900">
                  <Link to={`/novels/${novel.id}`} className="hover:text-brand-600 hover:underline">{novel.title}</Link>
                </h2>
                <p className="text-xs text-slate-500">
                  {novel.last_published_at ? `Updated ${formatDate(novel.last_published_at)}` : "No chapters published yet"}
                  {novel.draft_count > 0 && ` · ${novel.draft_count} drafts`}
                  {novel.scheduled_count > 0 && ` · ${novel.scheduled_count} scheduled`}
                </p>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/novels/${novel.id}/chapters/new`} aria-label={`Add chapter to ${novel.title}`}
                    className={buttonClasses("secondary")}>Add chapter</Link>
                  <Link to={`/novels/${novel.id}/chapters/upload`} aria-label={`Upload files to ${novel.title}`}
                    className={buttonClasses("secondary")}>Upload files</Link>
                  <Link to={`/novels/${novel.id}/edit`} aria-label={`Edit ${novel.title}`}
                    className={buttonClasses("secondary")}>Edit</Link>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function DashboardPage() {
  return (
    <RequireWriter>
      <Dashboard />
    </RequireWriter>
  );
}
