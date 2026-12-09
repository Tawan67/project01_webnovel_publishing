export const novelCard = (fields = {}) => ({
  id: 12, title: "Dark Magic Academy", cover_url: "/static/placeholder-cover.webp", author_name: "Mira",
  writer: { id: 5, display_name: "Tawan", avatar_url: "" }, type: "ORIGINAL", status: "ONGOING", rating: "GENERAL",
  tags: [], total_reads: 0, total_likes: 0, last_published_at: "2026-12-07T13:00:00Z", ...fields,
});

export const novelDetail = (fields = {}) => ({
  ...novelCard(), synopsis: "A boy with no magic.", illustrator: "", original_title: null, original_language: null,
  translator: null, related_links: [], chapter_count: 0, tags_changed_at: null, next_tag_change_at: null,
  is_liked: null, is_owner: false, created_at: "2026-12-01T00:00:00Z", updated_at: "2026-12-07T13:00:00Z", ...fields,
});

export const chapterDetail = (fields = {}) => ({
  id: 301, novel: { id: 12, title: "Dark Magic Academy", rating: "GENERAL" }, position: 2, title: "Chapter 2",
  content_html: "<p>The hall was silent.</p>", status: "PUBLISHED", publish_at: null,
  published_at: "2026-12-07T13:00:00Z", previous: { id: 300, title: "Chapter 1" }, next: { id: 302, title: "Chapter 3" },
  is_owner: false, ...fields,
});

export const comment = (fields = {}) => ({
  id: 77, chapter_id: 301, user: { id: 9, display_name: "Ploy", avatar_url: "" }, body: "Great chapter!",
  is_edited: false, is_deleted: false, created_at: "2026-12-07T12:00:00Z", updated_at: "2026-12-07T12:00:00Z",
  can_edit: false, can_delete: false, ...fields,
});

/** The starter tags (GET /tags/, by name). */
export const TAGS = [
  { id: 2, name: "comedy", slug: "comedy" },
  { id: 4, name: "drama", slug: "drama" },
  { id: 3, name: "glue", slug: "glue" },
  { id: 1, name: "romance", slug: "romance" },
];
