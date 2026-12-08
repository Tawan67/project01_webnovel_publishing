import { Link } from "react-router";
import { formatDate } from "../utils/formatDate.js";
import { linkClasses } from "./buttonClasses.js";
import Panel from "./Panel.jsx";

/**
 * A novel in a list: cover, title link, author, type / status and last update.
 * `children` is added under it (e.g. the writer dashboard's draft counts and buttons).
 */
export default function NovelCard({ novel, headingLevel = 3, children }) {
  const Heading = `h${headingLevel}`;
  return (
    <Panel as="article" className="flex gap-3 p-3 shadow-sm">
      <img src={novel.cover_url} alt="" className="aspect-[2/3] w-20 flex-none self-start rounded object-cover" />
      <div className="min-w-0 flex-1">
        <Heading className="font-semibold text-slate-900">
          <Link to={`/novels/${novel.id}`} className={linkClasses("subtle")}>{novel.title}</Link>
        </Heading>
        <p className="text-sm text-slate-600">{novel.author_name}</p>
        <p className="mt-1 text-xs text-slate-500">
          {novel.type === "TRANSLATED" ? "Translated" : "Original"} · {novel.status === "COMPLETED" ? "Completed" : "Ongoing"}
          {novel.rating === "ADULT_18" && " · 18+"}
        </p>
        {novel.last_published_at && (
          <p className="mt-1 text-xs text-slate-500">Updated {formatDate(novel.last_published_at)}</p>
        )}
        {children}
      </div>
    </Panel>
  );
}
