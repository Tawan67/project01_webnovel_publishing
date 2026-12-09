import { Link } from "react-router";
import { formatDate } from "../utils/formatDate.js";
import { linkClasses } from "./buttonClasses.js";
import Panel from "./Panel.jsx";
import TagChip from "./TagChip.jsx";

// Above the stretched title link, but clicks between the links / buttons still reach it and open the novel.
const ABOVE_LINK = "relative z-10 pointer-events-none [&_a]:pointer-events-auto [&_button]:pointer-events-auto";
const BADGE = "rounded-md border px-1.5 py-0.5 text-xs font-medium";
const BADGE_STYLES = {
  adult: "border-danger-200 bg-danger-50 text-danger-700",
  completed: "border-brand-100 bg-brand-50 text-brand-700",
  neutral: "border-line bg-surface-muted text-fg-muted",
};

/** Small label that is always visible (never only on hover, req_030). */
function Badge({ kind = "neutral", children }) {
  return <li className={`${BADGE} ${BADGE_STYLES[kind]}`}>{children}</li>;
}

/**
 * A novel in a list: cover, title link, author, type / status / 18+ badges, tag links and last update.
 * `children` is added under it (e.g. the writer dashboard's draft counts and buttons).
 * The whole card opens the novel: the title link's ::after covers the card ("stretched link"), so there is still
 * one link and no link inside a link. Links and buttons in the tag list and `children` sit above it (ABOVE_LINK).
 * Hover adds the "Drill" effect (DESIGN.md §5.3); it is decoration only.
 */
export default function NovelCard({ novel, headingLevel = 3, children }) {
  const Heading = `h${headingLevel}`;
  const completed = novel.status === "COMPLETED";
  return (
    <Panel as="article"
      className="relative flex gap-3 p-3 shadow-card transition duration-200 ease-drill hover:border-accent-500 hover:shadow-glow motion-safe:hover:-translate-y-1">
      <img src={novel.cover_url} alt=""
        className="aspect-[2/3] w-20 flex-none self-start rounded-lg border border-line object-cover" />
      <div className="min-w-0 flex-1">
        <Heading className="font-display text-lg leading-snug font-semibold text-fg">
          <Link to={`/novels/${novel.id}`} className={`${linkClasses("subtle")} after:absolute after:inset-0 after:rounded-lg`}>
            {novel.title}
          </Link>
        </Heading>
        <p className="text-sm text-fg-muted">{novel.author_name}</p>
        <ul aria-label="About this novel" className="mt-2 flex flex-wrap gap-1.5">
          {novel.rating === "ADULT_18" && <Badge kind="adult">18+</Badge>}
          <Badge>{novel.type === "TRANSLATED" ? "Translated" : "Original"}</Badge>
          <Badge kind={completed ? "completed" : "neutral"}>{completed ? "Completed" : "Ongoing"}</Badge>
        </ul>
        {novel.tags?.length > 0 && (
          <ul aria-label="Tags" className={`${ABOVE_LINK} mt-2 flex flex-wrap gap-1.5`}>
            {novel.tags.map((tag) => <li key={tag.id}><TagChip tag={tag} size="small" /></li>)}
          </ul>
        )}
        {novel.last_published_at && (
          <p className="mt-2 text-xs text-fg-subtle">Updated {formatDate(novel.last_published_at)}</p>
        )}
        {children && <div className={ABOVE_LINK}>{children}</div>}
      </div>
    </Panel>
  );
}
