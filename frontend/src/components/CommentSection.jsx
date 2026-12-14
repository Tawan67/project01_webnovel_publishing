import { useEffect, useState } from "react";
import { Link } from "react-router";
import { useAction } from "../hooks/useAction.js";
import { useAuth } from "../hooks/useAuth.js";
import { deleteComment, getComments, postComment, updateComment } from "../services/social.js";
import { formatDate } from "../utils/formatDate.js";
import Button from "./Button.jsx";
import { buttonClasses } from "./buttonClasses.js";
import ErrorMessage from "./ErrorMessage.jsx";
import ReportButton from "./ReportButton.jsx";
import TextField from "./TextField.jsx";

const MAX_LENGTH = 2000;

/** Adds `incoming` comments after `current`, skipping ones already shown (e.g. the user's own new comment). */
function merge(current, incoming) {
  const seen = new Set(current.map((c) => c.id));
  return [...current, ...incoming.filter((c) => !seen.has(c.id))];
}

/** The author edits their comment in place (req_018): Save sends PATCH /comments/{id}/, Cancel drops the change. */
function CommentEditForm({ comment, onSaved, onCancel }) {
  const [body, setBody] = useState(comment.body);
  const { run, busy, error } = useAction();
  const fieldError = error?.details?.body;

  function handleSubmit(event) {
    event.preventDefault();
    run(async () => onSaved(await updateComment(comment.id, body)));
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <TextField as="textarea" label="Edit your comment" rows={3} maxLength={MAX_LENGTH} autoFocus
        value={body} onChange={(e) => setBody(e.target.value)} error={fieldError} />
      {error && !fieldError && <ErrorMessage error={error} />}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={busy || !body.trim()}>Save</Button>
        <Button variant="secondary" onClick={onCancel} disabled={busy}>Cancel</Button>
      </div>
    </form>
  );
}

function CommentItem({ comment, onDelete, onUpdated }) {
  const [editing, setEditing] = useState(false);
  return (
    <li className="space-y-1 py-3">
      <p className="text-sm">
        <span className="font-medium text-fg">{comment.user.display_name}</span>{" "}
        <time dateTime={comment.created_at} className="text-fg-subtle">{formatDate(comment.created_at)}</time>
        {comment.is_edited && !comment.is_deleted && <span className="text-fg-subtle"> (edited)</span>}
      </p>
      {comment.is_deleted ? (
        <p className="text-sm italic text-fg-subtle">Comment deleted</p>
      ) : editing ? (
        <CommentEditForm comment={comment} onCancel={() => setEditing(false)}
          onSaved={(updated) => { onUpdated(updated); setEditing(false); }} />
      ) : (
        // Plain text: React escapes it, so HTML in a comment is shown as text, never rendered.
        <p className="whitespace-pre-line break-words text-fg-soft">{comment.body}</p>
      )}
      {!editing && !comment.is_deleted && (
        <div className="flex flex-wrap items-center gap-2">
          {comment.can_edit && (
            <Button variant="secondary" className="px-2 py-1 text-xs" onClick={() => setEditing(true)}>
              Edit comment
            </Button>
          )}
          {comment.can_delete && (
            <Button variant="danger" className="px-2 py-1 text-xs" onClick={() => onDelete(comment)}>
              Delete comment
            </Button>
          )}
          {/* can_edit = the user wrote it (admins cannot edit others' comments) */}
          <ReportButton targetType="COMMENT" targetId={comment.id} owned={comment.can_edit} className="px-2 py-1 text-xs" />
        </div>
      )}
    </li>
  );
}

/** Comments under a chapter (req_012): oldest first, "Load more" for the next page. */
export default function CommentSection({ chapterId }) {
  const { me } = useAuth();
  const [comments, setComments] = useState([]);
  const [count, setCount] = useState(0);
  const [nextPage, setNextPage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [body, setBody] = useState("");
  const [fieldError, setFieldError] = useState(null);
  const [posting, setPosting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getComments(chapterId)
      .then((page) => {
        if (cancelled) return;
        setComments(page.results);
        setCount(page.count);
        setNextPage(page.next ? 2 : null);
      })
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [chapterId]);

  async function loadMore() {
    setError(null);
    try {
      const page = await getComments(chapterId, nextPage);
      setComments((current) => merge(current, page.results));
      setNextPage(page.next ? nextPage + 1 : null);
    } catch (err) {
      setError(err);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setPosting(true);
    setFieldError(null);
    setError(null);
    try {
      const comment = await postComment(chapterId, body);
      setComments((current) => merge(current, [comment]));
      setCount((n) => n + 1);
      setBody("");
    } catch (err) {
      if (err.details?.body) setFieldError(err.details.body);
      else setError(err);
    } finally {
      setPosting(false);
    }
  }

  async function handleDelete(comment) {
    if (!window.confirm("Delete this comment?")) return;
    setError(null);
    try {
      await deleteComment(comment.id);
      setComments((current) =>
        current.map((c) => (c.id === comment.id ? { ...c, is_deleted: true, body: null, can_edit: false, can_delete: false } : c)),
      );
    } catch (err) {
      setError(err);
    }
  }

  return (
    <section aria-labelledby="comments" className="space-y-4 border-t border-line pt-6">
      <h2 id="comments" className="text-xl font-semibold">Comments ({count})</h2>
      <ErrorMessage error={error} />
      {loading ? (
        <p className="text-sm text-fg-subtle">Loading comments…</p>
      ) : comments.length === 0 ? (
        <p className="text-sm text-fg-subtle">No comments yet.</p>
      ) : (
        <ul aria-label="Comments" className="divide-y divide-line">
          {comments.map((comment) => (
            <CommentItem key={comment.id} comment={comment} onDelete={handleDelete}
              onUpdated={(updated) => setComments((current) => current.map((c) => (c.id === updated.id ? updated : c)))} />
          ))}
        </ul>
      )}
      {nextPage && <Button variant="secondary" onClick={loadMore}>Load more comments</Button>}

      {me ? (
        <form onSubmit={handleSubmit} className="space-y-2">
          <TextField
            as="textarea"
            label="Your comment"
            rows={3}
            maxLength={MAX_LENGTH}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            error={fieldError}
          />
          <Button type="submit" disabled={posting || !body.trim()}>Post comment</Button>
        </form>
      ) : (
        <Link to={`/signin?next=${encodeURIComponent(`/chapters/${chapterId}`)}`} className={buttonClasses("secondary")}>
          Sign in to comment
        </Link>
      )}
    </section>
  );
}
