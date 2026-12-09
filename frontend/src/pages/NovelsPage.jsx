import { Link, useSearchParams } from "react-router";
import { buttonClasses } from "../components/buttonClasses.js";
import NovelCard from "../components/NovelCard.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import TagPicker from "../components/TagPicker.jsx";
import TextField from "../components/TextField.jsx";
import { useApi } from "../hooks/useApi.js";
import { getTags, listNovels } from "../services/novels.js";

const FILTERS = ["tags", "type", "status", "sort", "page"];

/** Browse novels (req_020): filters live in the URL (`/novels?tags=romance,drama&sort=likes`), so links can be shared. */
export default function NovelsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const params = Object.fromEntries(FILTERS.map((key) => [key, searchParams.get(key) ?? ""]));
  const selectedTags = params.tags ? params.tags.split(",") : [];
  const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
  const tags = useApi(getTags, "tags");
  const novels = useApi(() => listNovels(params), `novels?${query}`);

  // Any filter change starts again from page 1.
  function update(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setSearchParams(next);
  }
  const page = Number(params.page) || 1;
  const pageLink = (n) => {
    const next = new URLSearchParams(searchParams);
    if (n > 1) next.set("page", String(n));
    else next.delete("page");
    return `/novels${next.size ? `?${next}` : ""}`;
  };

  return (
    <div className="space-y-6">
      <PageTitle>Browse novels</PageTitle>

      <section aria-label="Filters" className="space-y-4 rounded-lg border border-line bg-surface p-4">
        {tags.data && (
          <TagPicker tags={tags.data} valueKey="slug" selected={selectedTags} legend="Tags"
            hint="Novels with all the tags you pick."
            onChange={(slugs) => update("tags", slugs.join(","))} />
        )}
        <div className="grid gap-4 sm:grid-cols-3">
          <TextField as="select" label="Type" value={params.type} onChange={(e) => update("type", e.target.value)}>
            <option value="">Any</option>
            <option value="ORIGINAL">Original</option>
            <option value="TRANSLATED">Translated</option>
          </TextField>
          <TextField as="select" label="Status" value={params.status} onChange={(e) => update("status", e.target.value)}>
            <option value="">Any</option>
            <option value="ONGOING">Ongoing</option>
            <option value="COMPLETED">Completed</option>
          </TextField>
          <TextField as="select" label="Sort by" value={params.sort} onChange={(e) => update("sort", e.target.value)}>
            <option value="">Recently updated</option>
            <option value="likes">Most liked</option>
            <option value="reads">Most read</option>
          </TextField>
        </div>
      </section>

      {!novels.data ? (
        <PageState loading={novels.loading} error={novels.error} />
      ) : (
        <section aria-label="Results" className="space-y-4">
          <p className="text-sm text-fg-muted" aria-live="polite">
            {novels.data.count === 1 ? "1 novel" : `${novels.data.count} novels`}
          </p>
          {novels.data.results.length === 0 ? (
            <p className="text-fg-muted">No novels match these filters.</p>
          ) : (
            <ul className="grid gap-4 sm:grid-cols-2">
              {novels.data.results.map((novel) => (
                <li key={novel.id}><NovelCard novel={novel} headingLevel={2} /></li>
              ))}
            </ul>
          )}
          {(novels.data.previous || novels.data.next) && (
            <nav aria-label="Pages" className="flex flex-wrap items-center gap-3">
              {novels.data.previous && <Link to={pageLink(page - 1)} className={buttonClasses("secondary")}>Previous page</Link>}
              <span className="text-sm text-fg-muted">Page {page}</span>
              {novels.data.next && <Link to={pageLink(page + 1)} className={buttonClasses("secondary")}>Next page</Link>}
            </nav>
          )}
        </section>
      )}
    </div>
  );
}
