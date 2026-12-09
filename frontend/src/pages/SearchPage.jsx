import { Link, useSearchParams } from "react-router";
import { linkClasses } from "../components/buttonClasses.js";
import NovelResults from "../components/NovelResults.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import SearchForm from "../components/SearchForm.jsx";
import TagPicker from "../components/TagPicker.jsx";
import TextField from "../components/TextField.jsx";
import { useApi } from "../hooks/useApi.js";
import { getTags, listNovels } from "../services/novels.js";

const PARAMS = ["q", "tags", "sort", "page"];

/** Title search (req_015) with the tag filter: `/search?q=dark+magic&tags=romance`, so results can be shared. */
export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const params = Object.fromEntries(PARAMS.map((key) => [key, searchParams.get(key) ?? ""]));
  const selectedTags = params.tags ? params.tags.split(",") : [];
  const searching = params.q.trim() !== "";
  const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
  const tags = useApi(getTags, "tags");
  // Nothing is fetched until there is a query: without one this page has nothing to rank (see /novels to browse).
  const novels = useApi(() => (searching ? listNovels(params) : Promise.resolve(null)), `search?${query}`);

  // Any change starts again from page 1.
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
    return `/search?${next}`;
  };

  return (
    <div className="space-y-6">
      <PageTitle>Search</PageTitle>

      <section aria-label="Search options" className="space-y-4 rounded-lg border border-line bg-surface p-4">
        <SearchForm key={params.q} initialQuery={params.q} onSearch={(q) => update("q", q)} />
        {tags.data && (
          <TagPicker tags={tags.data} valueKey="slug" selected={selectedTags} legend="Tags"
            hint="Only novels with all the tags you pick."
            onChange={(slugs) => update("tags", slugs.join(","))} />
        )}
        <div className="sm:max-w-xs">
          <TextField as="select" label="Sort by" value={params.sort} onChange={(e) => update("sort", e.target.value)}>
            <option value="">Best match</option>
            <option value="recent">Recently updated</option>
            <option value="likes">Most liked</option>
            <option value="reads">Most read</option>
          </TextField>
        </div>
      </section>

      {!searching ? (
        <p className="text-fg-muted">
          Type a title (or part of one) to search. To look through every novel, <Link to="/novels" className={linkClasses()}>browse</Link>.
        </p>
      ) : !novels.data ? (
        <PageState loading={novels.loading} error={novels.error} />
      ) : (
        <NovelResults data={novels.data} page={page} pageLink={pageLink} emptyText="No titles match your search." />
      )}
    </div>
  );
}
