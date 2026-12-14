import { Link, useNavigate, useParams } from "react-router";
import AdminContentActions from "../components/admin/AdminContentActions.jsx";
import Button from "../components/Button.jsx";
import { buttonClasses, linkClasses } from "../components/buttonClasses.js";
import LikeButton from "../components/LikeButton.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import ReadMark from "../components/ReadMark.jsx";
import ReportButton from "../components/ReportButton.jsx";
import Panel from "../components/Panel.jsx";
import RestoreList from "../components/RestoreList.jsx";
import TagChip from "../components/TagChip.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { restoreChapter } from "../services/chapters.js";
import { deleteNovel, getDeletedChapters, getNovel, getNovelChapters } from "../services/novels.js";
import { formatDate } from "../utils/formatDate.js";

const LABELS = { ORIGINAL: "Original", TRANSLATED: "Translated", ONGOING: "Ongoing", COMPLETED: "Completed" };

function Field({ label, value }) {
  if (!value) return null;
  return (
    <div>
      <dt className="text-sm text-fg-subtle">{label}</dt>
      <dd className="text-fg">{value}</dd>
    </div>
  );
}

/** The owner's chapters deleted in the last 3 days, with Restore buttons (req_029). */
function DeletedChapters({ novelId, onRestored }) {
  const { data, reload } = useApi(() => getDeletedChapters(novelId), `deleted-chapters:${novelId}`);

  async function handleRestore(chapter) {
    await restoreChapter(chapter.id);
    reload();
    onRestored();
  }

  return <RestoreList title="Deleted chapters" label="Deleted chapters" items={data} onRestore={handleRestore} />;
}

export default function NovelPage() {
  const { novelId } = useParams();
  const { me } = useAuth();
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi(
    () => Promise.all([getNovel(novelId), getNovelChapters(novelId)]),
    `novel:${novelId}`,
  );
  if (loading || error) return <PageState loading={loading} error={error} />;

  const [novel, chapters] = data;
  const canManage = novel.is_owner && me?.active_role === "WRITER";

  async function handleDelete() {
    if (!window.confirm(`Delete "${novel.title}" and all its chapters?\n\nYou can restore it from your dashboard within 3 days.`)) return;
    await deleteNovel(novel.id);
    navigate("/");
  }

  return (
    <article className="space-y-8">
      <div className="flex flex-col gap-6 sm:flex-row">
        <img src={novel.cover_url} alt="" className="aspect-[2/3] w-44 flex-none self-start rounded-lg object-cover shadow" />
        <div className="min-w-0 flex-1 space-y-4">
          <PageTitle size="lg">{novel.title}</PageTitle>
          {novel.tags.length > 0 && (
            <ul className="flex flex-wrap gap-2" aria-label="Tags">
              {novel.tags.map((tag) => (
                <li key={tag.id}><TagChip tag={tag} /></li>
              ))}
            </ul>
          )}
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Field label="Author" value={novel.author_name} />
            <Field label="Writer" value={
              <Link to={`/writers/${novel.writer.id}`} className={linkClasses()}>{novel.writer.display_name}</Link>
            } />
            <Field label="Illustrator" value={novel.illustrator} />
            <Field label="Type" value={LABELS[novel.type]} />
            <Field label="Status" value={LABELS[novel.status]} />
            {novel.rating === "ADULT_18" && <Field label="Rating" value="18+" />}
            {novel.type === "TRANSLATED" && (
              <>
                <Field label="Original title" value={novel.original_title} />
                <Field label="Original language" value={novel.original_language} />
                <Field label="Translator" value={novel.translator} />
              </>
            )}
          </dl>
          <div className="flex flex-wrap items-center gap-2">
            <LikeButton key={novel.id} novel={novel} />
            <ReportButton key={`report-${novel.id}`} targetType="NOVEL" targetId={novel.id} owned={novel.is_owner} />
          </div>
          <AdminContentActions kind="novels" item={novel} after="/" />
          {canManage && (
            <div className="flex flex-wrap gap-2">
              <Link to={`/novels/${novel.id}/chapters/new`} className={buttonClasses()}>Add chapter</Link>
              <Link to={`/novels/${novel.id}/chapters/upload`} className={buttonClasses("secondary")}>Upload files</Link>
              <Link to={`/novels/${novel.id}/edit`} className={buttonClasses("secondary")}>Edit novel</Link>
              <Button variant="danger" onClick={handleDelete}>Delete novel</Button>
            </div>
          )}
        </div>
      </div>

      {novel.synopsis && (
        <section aria-labelledby="synopsis">
          <h2 id="synopsis" className="mb-2 text-xl font-semibold">Synopsis</h2>
          <p className="whitespace-pre-line text-fg-body">{novel.synopsis}</p>
        </section>
      )}

      {novel.related_links.length > 0 && (
        <section aria-labelledby="links">
          <h2 id="links" className="mb-2 text-xl font-semibold">Related links</h2>
          <ul className="list-inside list-disc">
            {novel.related_links.map((link) => (
              <li key={link.id}>
                <a href={link.url} target="_blank" rel="noopener noreferrer nofollow" className={linkClasses()}>
                  {link.label || link.url}
                </a>
              </li>
            ))}
          </ul>
        </section>
      )}

      {canManage && <DeletedChapters key={novel.id} novelId={novel.id} onRestored={reload} />}

      <section aria-labelledby="chapters">
        <h2 id="chapters" className="mb-2 text-xl font-semibold">Chapters</h2>
        {chapters.length === 0 ? (
          <p className="text-fg-subtle">No chapters yet.</p>
        ) : (
          <Panel as="ol" divided>
            {chapters.map((chapter) => (
              <li key={chapter.id} className="flex items-center justify-between gap-4 px-4 py-2">
                {/* Opened before: dimmed title + "✓ Read" (req_007) */}
                <Link to={`/chapters/${chapter.id}`} className={`${chapter.is_read ? "text-fg-muted" : "text-fg"} ${linkClasses("subtle")}`}>
                  {chapter.title}
                </Link>
                <span className="flex flex-none items-center gap-2 text-xs text-fg-subtle">
                  {chapter.is_read && <ReadMark />}
                  {formatDate(chapter.published_at)}
                </span>
              </li>
            ))}
          </Panel>
        )}
      </section>
    </article>
  );
}
