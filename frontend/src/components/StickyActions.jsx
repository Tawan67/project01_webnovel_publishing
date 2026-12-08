/**
 * A row of buttons that stays at the bottom of the screen while the page scrolls (previews, editors),
 * so the writer never has to scroll to the end of a long chapter. Put it last in the page's section.
 * Pass `as="nav"` for navigation links (reader toolbar).
 */
export default function StickyActions({ as: Tag = "div", label, status, children }) {
  return (
    <Tag role={Tag === "div" ? "group" : undefined} aria-label={label}
      className="sticky bottom-0 z-10 -mx-4 border-t border-slate-200 bg-white/95 px-4 py-3 shadow-[0_-2px_6px_rgba(15,23,42,0.06)] backdrop-blur">
      <div className="flex flex-wrap items-center gap-2">
        {status && <p className="w-full text-xs text-slate-500 sm:order-last sm:ml-auto sm:w-auto">{status}</p>}
        {children}
      </div>
    </Tag>
  );
}
