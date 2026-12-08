// Editor text ↔ chapter HTML. The writer types plain text; a blank line starts a new paragraph.
// An image is a paragraph of its own written as `[image: /media/chapters/<name>.webp]` (req_010); the
// editor's "Insert image" button adds it. The backend sanitises the HTML again (req_004), this only builds it.

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escapeHtml = (text) => text.replace(/[&<>"']/g, (ch) => ESCAPES[ch]);

const IMAGE_MARKER = /^\[image:\s*(\/media\/chapters\/[\w-]+\.webp)\s*\]$/;

/** The text that stands for an uploaded image in the editor. */
export const imageMarker = (url) => `[image: ${url}]`;

export function textToHtml(text) {
  return text
    .replace(/\r\n/g, "\n")
    .split(/\n\s*\n/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      const image = block.match(IMAGE_MARKER);
      if (image) return `<img src="${image[1]}" alt="">`;
      return `<p>${block.split("\n").map(escapeHtml).join("<br>")}</p>`;
    })
    .join("");
}

/** Back from stored HTML to editor text (for editing an existing chapter). */
export function htmlToText(html) {
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, "text/html");
  const root = doc.body.firstChild;
  // An image becomes its own paragraph, also when it sits inside a <p>.
  root.querySelectorAll("img").forEach((img) => {
    img.replaceWith(doc.createTextNode(`\n\n${imageMarker(img.getAttribute("src"))}\n\n`));
  });
  return [...root.childNodes]
    .map((node) => {
      if (node.nodeType !== Node.ELEMENT_NODE) return node.textContent;
      node.querySelectorAll("br").forEach((br) => br.replaceWith("\n"));
      return node.textContent;
    })
    .flatMap((text) => text.split(/\n\s*\n/))
    .map((block) => block.trim())
    .filter(Boolean)
    .join("\n\n");
}
