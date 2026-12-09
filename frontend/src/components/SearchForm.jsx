import { useState } from "react";
import Button from "./Button.jsx";
import SearchIcon from "./icons/SearchIcon.jsx";

const QUERY_MAX_LENGTH = 200; // API_SPEC.md → GET /novels/ `q`

/**
 * Title search box (req_015): in the header (`compact`) and on the /search page.
 * Calls `onSearch(query)` with the trimmed text; give it a `key` to reset it when the query in the URL changes.
 */
export default function SearchForm({ initialQuery = "", onSearch, compact = false }) {
  const [query, setQuery] = useState(initialQuery);

  function submit(event) {
    event.preventDefault();
    onSearch(query.trim());
  }

  return (
    <form role="search" aria-label="Search novels" onSubmit={submit} className="flex min-w-0 items-center gap-2">
      <input
        type="search"
        aria-label="Search titles"
        placeholder="Search titles…"
        value={query}
        maxLength={QUERY_MAX_LENGTH}
        onChange={(e) => setQuery(e.target.value)}
        className={`min-h-10 w-full min-w-0 rounded-md border border-line-strong bg-surface px-3 py-2 text-fg placeholder:text-fg-subtle focus:border-brand-600 focus:outline-none focus:ring-1 focus:ring-brand-600 ${compact ? "text-sm" : ""}`}
      />
      <Button type="submit" variant={compact ? "secondary" : "primary"} aria-label={compact ? "Search" : undefined}
        className="flex-none whitespace-nowrap">
        <SearchIcon />
        {!compact && <span>Search</span>}
      </Button>
    </form>
  );
}
