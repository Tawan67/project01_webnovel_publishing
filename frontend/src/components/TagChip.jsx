import { Link } from "react-router";
import { FOCUS_RING } from "./buttonClasses.js";

const SIZES = {
  normal: "min-h-10 px-3 text-sm",
  small: "min-h-7 px-2.5 text-xs pointer-coarse:min-h-10", // in novel cards; full tap height on touch (req_030)
};

/** A tag as a link to the novel list filtered by it (req_020). */
export default function TagChip({ tag, size = "normal" }) {
  return (
    <Link to={`/novels?tags=${encodeURIComponent(tag.slug)}`}
      className={`inline-flex items-center rounded-full border border-brand-100 bg-brand-50 font-medium text-brand-700 transition-colors hover:border-accent-500 ${SIZES[size]} ${FOCUS_RING}`}>
      {tag.name}
    </Link>
  );
}
