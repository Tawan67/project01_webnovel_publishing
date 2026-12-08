// Renders chapter HTML that the backend already sanitised with nh3 (only p, br, strong, em, u, h2, h3,
// blockquote, hr and own img — no scripts, handlers or styles). Used by BOTH the editor preview and the
// reader page, so the preview is exactly what readers see (req_004, TC-004-06).
const TAG_STYLES = [
  "mx-auto max-w-[68ch] font-reading text-lg leading-8 text-fg-soft",
  "[&_p]:mb-5",
  "[&_h2]:mt-8 [&_h2]:mb-4 [&_h2]:text-2xl [&_h2]:font-bold",
  "[&_h3]:mt-6 [&_h3]:mb-3 [&_h3]:text-xl [&_h3]:font-semibold",
  "[&_blockquote]:my-5 [&_blockquote]:border-l-4 [&_blockquote]:border-line-strong [&_blockquote]:pl-4",
  "[&_blockquote]:italic [&_blockquote]:text-fg-muted",
  "[&_hr]:my-8 [&_hr]:border-line-strong",
  "[&_img]:mx-auto [&_img]:my-6 [&_img]:h-auto [&_img]:max-w-full",
].join(" ");

export default function ChapterContent({ html }) {
  return <div data-testid="chapter-content" className={TAG_STYLES} dangerouslySetInnerHTML={{ __html: html }} />;
}
