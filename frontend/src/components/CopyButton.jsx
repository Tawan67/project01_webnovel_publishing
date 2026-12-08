import { useState } from "react";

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
      className="rounded border border-slate-300 px-2 py-0.5 text-xs text-slate-700 hover:bg-slate-100">
      {copied ? "Copied" : "Copy"}
    </button>
  );
}
