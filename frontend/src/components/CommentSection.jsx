import { useEffect, useState } from "react";
import { Link } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import { deleteComment, getComments, postComment } from "../services/social.js";
import { formatDate } from "../utils/formatDate.js";
import Button from "./Button.jsx";
import { buttonClasses } from "./buttonClasses.js";
import ErrorMessage from "./ErrorMessage.jsx";
import TextField from "./TextField.jsx";

const MAX_LENGTH = 2000;

/** Adds `incoming` comments after `current`, skipping ones already shown (e.g. the user's own new comment). */
function merge(current, incoming) {
  const seen = new Set(current.map((c) => c.id));
  return [...current, ...incoming.filter((c) => !seen.has(c.id))];
}

function CommentItem({ comment, onDelete }) {
  return (
    <li className="space-y-1 py-3">
      <p className="text-sm">
        <span className="font-medium text-slate-900">{comment.user.display_name}</span>{" "}
        <time dateTime={comment.created_at} className="text-slate-500">{formatDate(comment.created_at)}</time>
      </p>
      {comment.is_deleted ? (
        <p className="text-sm italic text-slate-500">Comment deleted</p>
      ) : (
        // Plain text: React escapes it, so HTML in a comment is shown as text, never rendered.
        <p className="whitespace-pre-line break-words text-slate-800">{comment.body}</p>
      )}
      {comment.can_delete && (
        <Button variant="danger" className="px-2 py-1 text-xs" onClick={() => onDelete(comment)}>
          Delete comment
        </Button>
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
    <section aria-labelledby="comments" className="space-y-4 border-t border-slate-200 pt-6">
      <h2 id="comments" className="text-xl font-semibold">Comments ({count})</h2>
      <ErrorMessage error={error} />
      {loading ? (
        <p className="text-sm text-slate-500">Loading comments…</p>
      ) : comments.length === 0 ? (
        <p className="text-sm text-slate-500">No comments yet.</p>
      ) : (
        <ul aria-label="Comments" className="divide-y divide-slate-200">
          {comments.map((comment) => (
            <CommentItem key={comment.id} comment={comment} onDelete={handleDelete} />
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
