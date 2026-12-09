/** Magnifying glass for search (req_015). Takes the text colour; decorative, the control around it carries the name. */
export default function SearchIcon({ className = "" }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" className={`flex-none ${className}`}>
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20l-4-4" />
    </svg>
  );
}
