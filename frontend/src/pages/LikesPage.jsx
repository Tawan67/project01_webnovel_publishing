import { useSearchParams } from "react-router";
import NovelResults from "../components/NovelResults.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import SignInPrompt from "../components/SignInPrompt.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { getMyLikes } from "../services/social.js";

function LikedNovels() {
  const [searchParams] = useSearchParams();
  const page = Number(searchParams.get("page")) || 1;
  const novels = useApi(() => getMyLikes(page), `my-likes:${page}`);
  const pageLink = (n) => `/likes${n > 1 ? `?page=${n}` : ""}`;

  if (!novels.data) return <PageState loading={novels.loading} error={novels.error} />;
  return (
    <NovelResults data={novels.data} page={page} pageLink={pageLink}
      emptyText="You have not liked any novels yet. Press Like on a novel page to add it here." />
  );
}

/** /likes — novels the signed-in user likes, most recently updated first (req_021). */
export default function LikesPage() {
  const { me, loading } = useAuth();

  if (loading) return <PageState loading />;
  return (
    <div className="space-y-6">
      <PageTitle>Liked novels</PageTitle>
      {me ? <LikedNovels /> : <SignInPrompt />}
    </div>
  );
}
