import { Link } from "react-router";
import { formatDate } from "../utils/formatDate.js";

export default function NovelCard({ novel }) {
  return (
    <article className="flex gap-3 rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
      <img src={novel.cover_url} alt="" className="aspect-[2/3] w-20 flex-none self-start rounded object-cover" />
      <div className="min-w-0">
        <h3 className="font-semibold text-slate-900">
          <Link to={`/novels/${novel.id}`} className="hover:text-brand-600 hover:underline">{novel.title}</Link>
        </h3>
        <p className="text-sm text-slate-600">{novel.author_name}</p>
        <p className="mt-1 text-xs text-slate-500">
          {novel.type === "TRANSLATED" ? "Translated" : "Original"} · {novel.status === "COMPLETED" ? "Completed" : "Ongoing"}
          {novel.rating === "ADULT_18" && " · 18+"}
        </p>
        {novel.last_published_at && (
          <p className="mt-1 text-xs text-slate-500">Updated {formatDate(novel.last_published_at)}</p>
        )}
      </div>
    </article>
  );
}
