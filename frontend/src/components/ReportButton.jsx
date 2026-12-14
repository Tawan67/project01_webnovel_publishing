import { useEffect, useId, useRef, useState } from "react";
import { useAction } from "../hooks/useAction.js";
import { useAuth } from "../hooks/useAuth.js";
import { reportContent } from "../services/social.js";
import Button from "./Button.jsx";
import ErrorMessage from "./ErrorMessage.jsx";
import TextField from "./TextField.jsx";

const MAX_REASON = 500;
const NAMES = { NOVEL: "novel", CHAPTER: "chapter", COMMENT: "comment" };

/** Modal form for the reason. A native <dialog>: Esc closes it and focus stays inside. */
function ReportDialog({ targetType, targetId, onSent, onClose }) {
  const dialogRef = useRef(null);
  const headingId = useId();
  const [reason, setReason] = useState("");
  const { run, busy, error } = useAction();
  const fieldError = error?.details?.reason;
  const alreadyReported = error?.code === "REPORT_ALREADY_OPEN";

  useEffect(() => {
    const dialog = dialogRef.current;
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", ""); // test DOMs without <dialog> support
    }
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    if (await run(() => reportContent(targetType, targetId, reason))) onSent();
  }

  return (
    <dialog ref={dialogRef} aria-labelledby={headingId} onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && onClose()}
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-lg bg-transparent p-0 backdrop:bg-overlay/50">
      <form onSubmit={handleSubmit} className="space-y-4 bg-surface p-4">
        <h2 id={headingId} className="font-semibold text-fg">Report this {NAMES[targetType]}</h2>
        <TextField as="textarea" label="Why are you reporting it?" rows={4} maxLength={MAX_REASON} required autoFocus
          value={reason} onChange={(e) => setReason(e.target.value)} error={fieldError}
          hint={`${reason.length} / ${MAX_REASON} characters. An admin will review your report.`} />
        {alreadyReported && <ErrorMessage>You already reported this. An admin will review it.</ErrorMessage>}
        {error && !fieldError && !alreadyReported && <ErrorMessage error={error} />}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button type="submit" disabled={busy || !reason.trim()}>Send report</Button>
        </div>
      </form>
    </dialog>
  );
}

/**
 * "Report" button for a novel, chapter or comment (req_024). Shown only to signed-in users who do not
 * own the content (`owned`); after sending it says "Report sent".
 * targetType: "NOVEL" | "CHAPTER" | "COMMENT"
 */
export default function ReportButton({ targetType, targetId, owned = false, className = "" }) {
  const { me } = useAuth();
  const [open, setOpen] = useState(false);
  const [sent, setSent] = useState(false);
  if (!me || owned) return null;

  if (sent) return <p role="status" className={`text-sm text-fg-subtle ${className}`}>Report sent</p>;
  return (
    <>
      <Button variant="secondary" className={className} onClick={() => setOpen(true)}>
        Report {NAMES[targetType]}
      </Button>
      {open && (
        <ReportDialog targetType={targetType} targetId={targetId} onClose={() => setOpen(false)}
          onSent={() => { setOpen(false); setSent(true); }} />
      )}
    </>
  );
}
