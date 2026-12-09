import { useEffect, useRef } from "react";
import { Link } from "react-router";
import { useApi } from "../hooks/useApi.js";
import { getNovelChapters } from "../services/novels.js";
import Button from "./Button.jsx";
import ErrorMessage from "./ErrorMessage.jsx";
import ReadMark from "./ReadMark.jsx";

/**
 * "Contents" pop-up of the reader page (req_006): every published chapter of the novel, the current one
 * highlighted and scrolled into view; other chapters opened before show "✓ Read" (req_007). A native modal <dialog>: Esc closes it and focus stays inside.
 * Render it only while open; `onClose` is called for Esc, Close, a click outside or choosing a chapter.
 */
export default function ChapterContentsDialog({ novel, currentId, onClose }) {
  const dialogRef = useRef(null);
  const { data: chapters, error, loading } = useApi(() => getNovelChapters(novel.id), `chapters:${novel.id}`);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", ""); // test DOMs without <dialog> support
    }
  }, []);

  useEffect(() => {
    dialogRef.current.querySelector('[aria-current="page"]')?.scrollIntoView?.({ block: "center" });
  }, [chapters]);

  return (
    <dialog ref={dialogRef} aria-labelledby="contents-heading" onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && onClose()}
      className="m-0 h-dvh max-h-none w-screen max-w-none bg-transparent p-0 backdrop:bg-overlay/50 sm:m-auto sm:h-auto sm:max-h-[80vh] sm:w-full sm:max-w-md">
      <div className="flex h-full max-h-[inherit] flex-col bg-surface sm:rounded-lg">
        <div className="flex items-center gap-3 border-b border-line px-4 py-3">
          <div className="min-w-0 flex-1">
            <h2 id="contents-heading" className="font-semibold text-fg">Contents</h2>
            <p className="truncate text-sm text-fg-subtle">{novel.title}</p>
          </div>
          <Button variant="secondary" onClick={onClose}>Close</Button>
        </div>
        <div className="flex-1 overflow-y-auto">
          {loading && <p className="p-4 text-sm text-fg-subtle">Loading…</p>}
          {error && <div className="p-4"><ErrorMessage error={error} /></div>}
          {chapters && (
            <ol aria-label="Chapters" className="divide-y divide-line-soft">
              {chapters.map((chapter) => {
                const current = chapter.id === currentId;
                return (
                  <li key={chapter.id}>
                    <Link to={`/chapters/${chapter.id}`} onClick={onClose} aria-current={current ? "page" : undefined}
                      className={`flex items-center justify-between gap-3 px-4 py-3 text-sm hover:bg-surface-muted focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-600 ${current ? "bg-brand-50 font-semibold text-brand-700" : chapter.is_read ? "text-fg-muted" : "text-fg-soft"}`}>
                      <span className="min-w-0">{chapter.title}</span>
                      {chapter.is_read && !current && <ReadMark />}
                    </Link>
                  </li>
                );
              })}
            </ol>
          )}
        </div>
      </div>
    </dialog>
  );
}
