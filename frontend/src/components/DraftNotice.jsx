import Button from "./Button.jsx";

/** Tells the writer that unsaved work from earlier in this tab was brought back (req_004, req_005). */
export default function DraftNotice({ children, onDiscard }) {
  return (
    <div role="status" className="flex flex-wrap items-center gap-3 rounded-md border border-info-200 bg-info-50 px-4 py-3 text-sm text-info-900">
      <p className="flex-1">{children}</p>
      {onDiscard && <Button variant="secondary" onClick={onDiscard}>Discard</Button>}
    </div>
  );
}
