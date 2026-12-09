/** "✓ Read" label on a chapter the viewer has opened before (`ChapterListItem.is_read`, req_007). */
export default function ReadMark() {
  return (
    <span className="inline-flex flex-none items-center gap-1 rounded-md border border-line px-1.5 py-0.5 text-xs font-medium text-success-700">
      <span aria-hidden="true">✓</span><span>Read</span>
    </span>
  );
}
