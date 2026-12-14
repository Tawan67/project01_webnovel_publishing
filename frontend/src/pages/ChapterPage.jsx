import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import AdminContentActions from "../components/admin/AdminContentActions.jsx";
import Button from "../components/Button.jsx";
import { buttonClasses, linkClasses } from "../components/buttonClasses.js";
import ChapterContent from "../components/ChapterContent.jsx";
import ChapterContentsDialog from "../components/ChapterContentsDialog.jsx";
import CommentSection from "../components/CommentSection.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import ReportButton from "../components/ReportButton.jsx";
import StickyActions from "../components/StickyActions.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { useReaderHeader } from "../hooks/useReaderHeader.js";
import { deleteChapter, getChapter } from "../services/chapters.js";
import { formatDate } from "../utils/formatDate.js";
import DrillArrowIcon from "../components/icons/DrillArrowIcon.jsx";

/** Previous / next links at the end of the chapter, before the comments. */
function ChapterNav({ chapter, where }) {
  return (
    <nav aria-label={`Chapter navigation (${where})`} className="flex justify-between gap-4 border-t border-line pt-4">
      {chapter.previous ? (
        <Link to={`/chapters/${chapter.previous.id}`} rel="prev" className={buttonClasses("secondary")}>
          ← Previous chapter
        </Link>
      ) : <span />}
      {chapter.next ? (
        <Link to={`/chapters/${chapter.next.id}`} rel="next" className={`group ${buttonClasses("secondary")}`}>
          Next chapter <DrillArrowIcon />
        </Link>
      ) : <span />}
    </nav>
  );
}

const toolbarItem = `${buttonClasses("secondary", "compact")} flex-1`;

/** One toolbar link; disabled (not a link) when there is no such chapter. Short text on small screens. */
function ToolbarLink({ to, rel, label, short, long, icon }) {
  const text = (
    <>
      <span aria-hidden="true" className="sm:hidden">{short}</span>
      <span aria-hidden="true" className="hidden sm:inline">{long}</span>
      {icon}
    </>
  );
  // No such chapter: a greyed-out placeholder that keeps the toolbar layout; hidden from screen readers.
  if (!to) return <span aria-hidden="true" className={`${toolbarItem} cursor-not-allowed opacity-40`}>{text}</span>;
  return <Link to={to} rel={rel} aria-label={label} className={`group ${toolbarItem}`}>{text}</Link>;
}

/** Sticky reader toolbar (req_006): Previous · Contents · Next. Novel info is in the site header. */
function ReaderToolbar({ chapter, onContents }) {
  return (
    <StickyActions as="nav" label="Reader toolbar">
      <ToolbarLink to={chapter.previous && `/chapters/${chapter.previous.id}`} rel="prev" label="Previous chapter"
        short="← Prev" long="← Previous" />
      <button type="button" onClick={onContents} className={toolbarItem} aria-haspopup="dialog">Contents</button>
      <ToolbarLink to={chapter.next && `/chapters/${chapter.next.id}`} rel="next" label="Next chapter"
        short="Next" long="Next" icon={<DrillArrowIcon />} />
    </StickyActions>
  );
}

export default function ChapterPage() {
  const { chapterId } = useParams();
  const { me } = useAuth();
  const navigate = useNavigate();
  const { data: chapter, error, loading } = useApi(() => getChapter(chapterId), `chapter:${chapterId}`);
  const [contentsOpen, setContentsOpen] = useState(false);
  useReaderHeader(chapter?.novel.id);
  // A new chapter (Next / Previous / Contents) starts at the top, not where the last one was scrolled to.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [chapterId]);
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
          <p className="text-sm text-fg-subtle">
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
        <ReportButton key={chapter.id} targetType="CHAPTER" targetId={chapter.id} owned={chapter.is_owner} />
      </header>
      <ChapterContent html={chapter.content_html} />
      <ChapterNav chapter={chapter} where="bottom" />
      {chapter.status === "PUBLISHED" && <CommentSection key={chapter.id} chapterId={chapter.id} />}
      <ReaderToolbar chapter={chapter} onContents={() => setContentsOpen(true)} />
      {contentsOpen && (
        <ChapterContentsDialog novel={chapter.novel} currentId={chapter.id} onClose={() => setContentsOpen(false)} />
      )}
    </article>
  );
}
