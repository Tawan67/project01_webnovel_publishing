import { useState } from "react";
import { Link } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import { likeNovel, unlikeNovel } from "../services/social.js";
import Button from "./Button.jsx";
import { buttonClasses } from "./buttonClasses.js";
import ErrorMessage from "./ErrorMessage.jsx";

function countText(total) {
  return `${total} ${total === 1 ? "like" : "likes"}`;
}

/** Like / unlike a novel (req_012). Guests are sent to sign in and come back to this page. */
export default function LikeButton({ novel }) {
  const { me } = useAuth();
  const [state, setState] = useState({ liked: Boolean(novel.is_liked), total: novel.total_likes });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function toggle() {
    setBusy(true);
    setError(null);
    try {
      const result = state.liked ? await unlikeNovel(novel.id) : await likeNovel(novel.id);
      setState({ liked: result.is_liked, total: result.total_likes });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-3">
        {me ? (
          <Button variant={state.liked ? "primary" : "secondary"} aria-pressed={state.liked} disabled={busy} onClick={toggle}>
            <span aria-hidden="true">{state.liked ? "♥" : "♡"}</span>
            {state.liked ? "Liked" : "Like"}
          </Button>
        ) : (
          <Link to={`/signin?next=${encodeURIComponent(`/novels/${novel.id}`)}`} className={buttonClasses("secondary")}>
            <span aria-hidden="true">♡</span>
            Sign in to like
          </Link>
        )}
        <span className="text-sm text-slate-600">{countText(state.total)}</span>
      </div>
      <ErrorMessage error={error} />
    </div>
  );
}
