import { Link, useNavigate, useParams } from "react-router";
import AdminContentActions from "../components/admin/AdminContentActions.jsx";
import Button from "../components/Button.jsx";
import { buttonClasses, linkClasses } from "../components/buttonClasses.js";
import ChapterContent from "../components/ChapterContent.jsx";
import CommentSection from "../components/CommentSection.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { deleteChapter, getChapter } from "../services/chapters.js";
import { formatDate } from "../utils/formatDate.js";

function ChapterNav({ chapter, where }) {
  return (
    <nav aria-label={`Chapter navigation (${where})`} className="flex justify-between gap-4 border-t border-slate-200 pt-4">
      {chapter.previous ? (
        <Link to={`/chapters/${chapter.previous.id}`} rel="prev" className={buttonClasses("secondary")}>
          ← Previous chapter
        </Link>
      ) : <span />}
      {chapter.next ? (
        <Link to={`/chapters/${chapter.next.id}`} rel="next" className={buttonClasses("secondary")}>
          Next chapter →
        </Link>
      ) : <span />}
    </nav>
  );
}

export default function ChapterPage() {
  const { chapterId } = useParams();
  const { me } = useAuth();
  const navigate = useNavigate();
  const { data: chapter, error, loading } = useApi(() => getChapter(chapterId), `chapter:${chapterId}`);
  if (loading || error) return <PageState loading={loading} error={error} />;

  const canManage = chapter.is_owner && me?.active_role === "WRITER";

  async function handleDelete() {
    if (!window.confirm(`Delete "${chapter.title}"?\n\nYou can restore it from the novel page within 3 days.`)) return;
    await deleteChapter(chapter.id);
    navigate(`/novels/${chapter.novel.id}`);
  }

  return (
    <article className="mx-auto max-w-2xl space-y-6">
      <header className="space-y-1">
        <Link to={`/novels/${chapter.novel.id}`} className={`text-sm ${linkClasses()}`}>
          {chapter.novel.title}
        </Link>
        <PageTitle>{chapter.title}</PageTitle>
        {chapter.published_at && (
          <p className="text-sm text-slate-500">
            Published <time dateTime={chapter.published_at}>{formatDate(chapter.published_at)}</time>
          </p>
        )}
        {canManage && (
          <div className="flex gap-2 pt-2">
            <Link to={`/chapters/${chapter.id}/edit`} className={buttonClasses("secondary")}>Edit chapter</Link>
            <Button variant="danger" onClick={handleDelete}>Delete chapter</Button>
          </div>
        )}
        <AdminContentActions kind="chapters" item={chapter} after={`/novels/${chapter.novel.id}`} />
      </header>
      <ChapterNav chapter={chapter} where="top" />
      <ChapterContent html={chapter.content_html} />
      <ChapterNav chapter={chapter} where="bottom" />
      {chapter.status === "PUBLISHED" && <CommentSection key={chapter.id} chapterId={chapter.id} />}
    </article>
  );
}
