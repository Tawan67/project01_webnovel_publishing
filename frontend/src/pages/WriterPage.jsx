import { useParams, useSearchParams } from "react-router";
import NovelResults from "../components/NovelResults.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import UserAvatar from "../components/UserAvatar.jsx";
import { useApi } from "../hooks/useApi.js";
import { getWriter } from "../services/account.js";
import { listNovels } from "../services/novels.js";
import { formatDate } from "../utils/formatDate.js";

const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** The writer's visible novels, page from the URL (`/writers/5?page=2`). */
function WriterNovels({ writerId }) {
  const [searchParams] = useSearchParams();
  const page = Number(searchParams.get("page")) || 1;
  const novels = useApi(() => listNovels({ writer: writerId, page: page > 1 ? page : "" }), `writer-novels:${writerId}:${page}`);
  const pageLink = (n) => `/writers/${writerId}${n > 1 ? `?page=${n}` : ""}`;

  if (!novels.data) return <PageState loading={novels.loading} error={novels.error} />;
  return <NovelResults data={novels.data} page={page} pageLink={pageLink} emptyText="No novels yet." />;
}

/** /writers/:writerId — Writer info page (req_016): name, avatar, counts and all their novels. */
export default function WriterPage() {
  const { writerId } = useParams();
  const info = useApi(() => getWriter(writerId), `writer:${writerId}`);

  if (!info.data) return <PageState loading={info.loading} error={info.error} />;
  const { writer, novel_count: novelCount, total_likes: totalLikes, joined_at: joinedAt } = info.data;
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <UserAvatar user={writer} size="large" />
        <div className="min-w-0">
          <PageTitle>{writer.display_name}</PageTitle>
          <p className="text-sm text-fg-muted">
            {plural(novelCount, "novel")} · {plural(totalLikes, "like")} · Member since {formatDate(joinedAt)}
          </p>
        </div>
      </div>
      <WriterNovels key={writerId} writerId={writerId} />
    </div>
  );
}
