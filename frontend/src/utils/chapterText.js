// Phase 1 editor: the writer types plain text; a blank line starts a new paragraph.
// The backend sanitises the HTML again (req_004), this only builds it.

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escapeHtml = (text) => text.replace(/[&<>"']/g, (ch) => ESCAPES[ch]);

export function textToHtml(text) {
  return text
    .replace(/\r\n/g, "\n")
    .split(/\n\s*\n/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => `<p>${block.split("\n").map(escapeHtml).join("<br>")}</p>`)
    .join("");
}

/** Back from stored HTML to editor text (for editing an existing chapter). */
export function htmlToText(html) {
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, "text/html");
  const blocks = [...doc.body.firstChild.children];
  return blocks
    .map((el) => {
      el.querySelectorAll("br").forEach((br) => br.replaceWith("\n"));
      return el.textContent.trim();
    })
    .filter(Boolean)
    .join("\n\n");
}
