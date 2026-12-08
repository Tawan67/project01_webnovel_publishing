/**
 * "Next" arrow as a drill bit (DESIGN.md §4.2): a grooved shaft with a sharp head pointing right.
 * Takes the text colour (currentColor). Decorative: the link or button around it carries the name.
 * Inside an element with `group`, it shoots forward a little on hover / press (only with motion allowed).
 */
export default function DrillArrowIcon({ className = "" }) {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false"
      className={`flex-none transition-transform duration-150 ease-drill motion-safe:group-hover:translate-x-0.5 motion-safe:group-active:translate-x-1 ${className}`}>
      <path d="M3 12h6" />
      <path d="M9 7.5L22 12 9 16.5z" />
      <path d="M13 9l2 6" />
    </svg>
  );
}
