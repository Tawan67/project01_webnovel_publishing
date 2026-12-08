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
      <Heading id={id} className={`mb-4 font-semibold text-fg ${level === 2 ? "text-xl" : "text-lg"}`}>{title}</Heading>
      {!novels && state}
      {novels?.length === 0 && <p className="text-fg-subtle">{empty}</p>}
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
      {/* Hero "The Breakthrough Showcase" (DESIGN.md §5.4) */}
      <section aria-labelledby="home-title"
        className="flex flex-col items-center gap-6 rounded-lg border border-line bg-radial-[at_20%_40%] from-accent-500/15 via-surface to-canvas px-4 py-8 text-center sm:flex-row sm:px-8 sm:text-left">
        <img src="/brand/logo-384.webp" alt="" width="160" height="160" className="size-32 flex-none sm:size-40" />
        <div className="space-y-4">
          <PageTitle id="home-title" size="lg" className="md:text-4xl">
            <span className="text-brand-600">Spiral</span>Novel
          </PageTitle>
          <p className="text-fg-body">From the vortex to the breakthrough: stories worth drilling into.</p>
          <div className="flex flex-wrap justify-center gap-3 sm:justify-start">
            <a href={hasRecommended ? "#recommended" : "#recently-updated"} className={buttonClasses()}>Start reading</a>
            {me?.active_role === "WRITER" && (
              <Link to="/novels/new" className={buttonClasses("secondary")}>Create novel</Link>
            )}
          </div>
        </div>
      </section>

      <NovelSection id="recently-updated" title="Recently updated" novels={data?.recently_updated}
        state={<PageState loading={loading} error={error} />} empty="No novels yet." />

      {hasRecommended && (
        <section aria-labelledby="recommended" className="space-y-6">
          <h2 id="recommended" className="text-xl font-semibold text-fg">Recommended</h2>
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
