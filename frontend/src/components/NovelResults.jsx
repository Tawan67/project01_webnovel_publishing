import { Link } from "react-router";
import { buttonClasses } from "./buttonClasses.js";
import NovelCard from "./NovelCard.jsx";

/** A page of `NovelCard`s from `GET /novels/` with the count and Previous / Next page links (browse and search). */
export default function NovelResults({ data, page, pageLink, emptyText }) {
  return (
    <section aria-label="Results" className="space-y-4">
      <p className="text-sm text-fg-muted" aria-live="polite">
        {data.count === 1 ? "1 novel" : `${data.count} novels`}
      </p>
      {data.results.length === 0 ? (
        <p className="text-fg-muted">{emptyText}</p>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2">
          {data.results.map((novel) => (
            <li key={novel.id}><NovelCard novel={novel} headingLevel={2} /></li>
          ))}
        </ul>
      )}
      {(data.previous || data.next) && (
        <nav aria-label="Pages" className="flex flex-wrap items-center gap-3">
          {data.previous && <Link to={pageLink(page - 1)} className={buttonClasses("secondary")}>Previous page</Link>}
          <span className="text-sm text-fg-muted">Page {page}</span>
          {data.next && <Link to={pageLink(page + 1)} className={buttonClasses("secondary")}>Next page</Link>}
        </nav>
      )}
    </section>
  );
}
