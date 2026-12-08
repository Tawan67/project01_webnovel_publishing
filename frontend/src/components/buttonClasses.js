const BASE =
  "inline-flex items-center justify-center gap-2 rounded-md py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed";
const SIZES = {
  normal: "px-4",
  compact: "px-2 sm:px-4", // several buttons in one row on a 360 px screen (reader toolbar)
};
const VARIANTS = {
  primary: "bg-brand-600 text-white hover:bg-brand-700 disabled:bg-slate-400",
  secondary: "border border-slate-300 bg-white text-slate-800 hover:bg-slate-100 disabled:text-slate-400",
  danger: "border border-red-300 bg-white text-red-700 hover:bg-red-50",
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
  return LINKS[variant];
}
