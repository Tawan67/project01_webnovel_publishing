import { Link } from "react-router";
import { buttonClasses } from "../components/buttonClasses.js";
import NovelCard from "../components/NovelCard.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { getHome } from "../services/novels.js";

/** A titled list of novel cards. Renders nothing when empty unless an `empty` message is given. */
function NovelSection({ id, title, level = 2, novels, state, empty }) {
  const Heading = `h${level}`;
  if (!novels && !state) return null;
  if (novels?.length === 0 && !empty) return null;
  return (
    <section aria-labelledby={id}>
      <Heading id={id} className={`mb-4 font-semibold text-slate-900 ${level === 2 ? "text-xl" : "text-lg"}`}>{title}</Heading>
      {!novels && state}
      {novels?.length === 0 && <p className="text-slate-500">{empty}</p>}
      {novels?.length > 0 && (
        <ul className="grid gap-4 sm:grid-cols-2">
          {novels.map((novel) => (
            <li key={novel.id}><NovelCard novel={novel} /></li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function HomePage() {
  const { me } = useAuth();
  const { data, error, loading } = useApi(getHome, "home");
  const recommended = data?.recommended ?? { most_liked: [], most_read: [] };
  const hasRecommended = recommended.most_liked.length > 0 || recommended.most_read.length > 0;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center gap-4">
        <PageTitle size="lg">Web Novel</PageTitle>
        {me?.active_role === "WRITER" && (
          <Link to="/novels/new" className={`ml-auto ${buttonClasses()}`}>Create novel</Link>
        )}
      </div>

      <NovelSection id="recently-updated" title="Recently updated" novels={data?.recently_updated}
        state={<PageState loading={loading} error={error} />} empty="No novels yet." />

      {hasRecommended && (
        <section aria-labelledby="recommended" className="space-y-6">
          <h2 id="recommended" className="text-xl font-semibold text-slate-900">Recommended</h2>
          <NovelSection id="most-liked" title="Most liked" level={3} novels={recommended.most_liked} />
          <NovelSection id="most-read" title="Most read" level={3} novels={recommended.most_read} />
        </section>
      )}

      {data?.liked_recently_updated && (
        <NovelSection id="liked-updates" title="Updates from novels you like" novels={data.liked_recently_updated}
          empty="Like a novel to see its new chapters here." />
      )}
    </div>
  );
}
