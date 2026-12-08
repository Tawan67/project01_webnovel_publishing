import { Link } from "react-router";
import { buttonClasses } from "../components/buttonClasses.js";
import NovelCard from "../components/NovelCard.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import RestoreList from "../components/RestoreList.jsx";
import { useApi } from "../hooks/useApi.js";
import { getDeletedNovels, getMyNovels, restoreNovel } from "../services/novels.js";

/** "No chapters published yet · 2 drafts · 1 scheduled" (only the parts that apply). */
function writerNotes(novel) {
  return [
    !novel.last_published_at && "No chapters published yet",
    novel.draft_count > 0 && `${novel.draft_count} drafts`,
    novel.scheduled_count > 0 && `${novel.scheduled_count} scheduled`,
  ].filter(Boolean).join(" · ");
}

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
        <PageTitle id="dashboard-heading">Writer dashboard</PageTitle>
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
            <li key={novel.id}>
              <NovelCard novel={novel} headingLevel={2}>
                <p className="mt-1 text-xs text-slate-500">{writerNotes(novel)}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Link to={`/novels/${novel.id}/chapters/new`} aria-label={`Add chapter to ${novel.title}`}
                    className={buttonClasses("secondary")}>Add chapter</Link>
                  <Link to={`/novels/${novel.id}/chapters/upload`} aria-label={`Upload files to ${novel.title}`}
                    className={buttonClasses("secondary")}>Upload files</Link>
                  <Link to={`/novels/${novel.id}/edit`} aria-label={`Edit ${novel.title}`}
                    className={buttonClasses("secondary")}>Edit</Link>
                </div>
              </NovelCard>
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
