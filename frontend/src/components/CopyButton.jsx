import { useState } from "react";
import { FOCUS_RING } from "./buttonClasses.js";

/** Copies `text` to the clipboard; the label says "Copied" for a moment afterwards (req_017). */
export default function CopyButton({ text, label }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <button type="button" onClick={handleCopy} aria-label={label}
      className={`inline-flex min-h-10 items-center rounded-md border border-line-strong px-3 text-xs text-fg-body hover:bg-surface-strong ${FOCUS_RING}`}>
      {copied ? "Copied" : "Copy"}
    </button>
  );
}
