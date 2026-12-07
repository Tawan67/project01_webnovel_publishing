import { Link } from "react-router";
import { buttonClasses } from "../components/buttonClasses.js";
import NovelCard from "../components/NovelCard.jsx";
import PageState from "../components/PageState.jsx";
import { useApi } from "../hooks/useApi.js";
import { useAuth } from "../hooks/useAuth.js";
import { getHome } from "../services/novels.js";

export default function HomePage() {
  const { me } = useAuth();
  const { data, error, loading } = useApi(getHome, "home");

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center gap-4">
        <h1 className="text-3xl font-bold text-slate-900">Web Novel</h1>
        {me?.active_role === "WRITER" && (
          <Link to="/novels/new" className={`ml-auto ${buttonClasses()}`}>Create novel</Link>
        )}
      </div>

      <section aria-labelledby="recently-updated">
        <h2 id="recently-updated" className="mb-4 text-xl font-semibold text-slate-900">Recently updated</h2>
        {(loading || error) && <PageState loading={loading} error={error} />}
        {data && data.recently_updated.length === 0 && (
          <p className="text-slate-500">No novels yet.</p>
        )}
        {data && data.recently_updated.length > 0 && (
          <ul className="grid gap-4 sm:grid-cols-2">
            {data.recently_updated.map((novel) => (
              <li key={novel.id}><NovelCard novel={novel} /></li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
