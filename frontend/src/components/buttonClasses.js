// Keyboard focus ring for everything clickable (DESIGN.md §5.1); never remove it without a replacement.
export const FOCUS_RING = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600";

const BASE =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-md py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed " +
  FOCUS_RING;
const SIZES = {
  normal: "px-4",
  compact: "px-2 sm:px-4", // several buttons in one row on a 360 px screen (reader toolbar)
};
const VARIANTS = {
  // The shine (DESIGN.md §5.2) is decoration only: a light streak that crosses once on hover / keyboard focus.
  primary:
    "relative overflow-hidden bg-brand-600 text-on-brand hover:bg-brand-700 disabled:bg-disabled " +
    "after:pointer-events-none after:absolute after:inset-0 after:-translate-x-full after:bg-linear-[110deg] " +
    "after:from-transparent after:via-sheen/35 after:to-transparent " +
    "motion-safe:not-disabled:hover:after:animate-shine motion-safe:focus-visible:after:animate-shine",
  secondary: "border border-line-strong bg-surface text-fg-soft hover:bg-surface-strong disabled:text-disabled",
  danger: "border border-danger-300 bg-surface text-danger-700 hover:bg-danger-50",
};

/** Button look for <button> (Button.jsx) and for links that look like buttons. */
export function buttonClasses(variant = "primary", size = "normal") {
  return `${BASE} ${SIZES[size]} ${VARIANTS[variant]}`;
}

const LINKS = {
  primary: "text-brand-600 hover:underline", // a link in text
  subtle: "hover:text-brand-600 hover:underline", // a title that is also a link (keeps its own colour)
};

/** Text link look for <Link> and <a>. Add layout classes (text-sm, mt-4, …) next to it. */
export function linkClasses(variant = "primary") {
  return `${LINKS[variant]} rounded-sm ${FOCUS_RING}`;
}
