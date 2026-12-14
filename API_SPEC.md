# API Spec — SpiralNovel (Web Novel Publishing Platform)

Based on PRD v0.9 and `DB_DIAGRAM.md`. This is the contract between frontend and backend: if something is not here, add it here first.

---

## 1. Conventions

### Base URL
- All endpoints: **`/api/v1/`** (paths below omit this prefix). Example: `GET /novels/` = `GET /api/v1/novels/`.
- The frontend always calls relative paths (`/api/v1/...`); nginx (prod) / Vite (dev) proxy them to Django.

### Format
- Request and response bodies are JSON (`Content-Type: application/json`), except file uploads (`multipart/form-data`).
- Field names are `snake_case`.
- IDs are integers.
- Enum values are UPPER_CASE strings (see `DB_DIAGRAM.md`).

### Authentication
- Session cookie set by django-allauth after Google sign-in. No tokens, no passwords.
- Requests that change data (`POST`, `PUT`, `PATCH`, `DELETE`) must send header **`X-CSRFToken`** with the value of the `csrftoken` cookie (get it from `GET /auth/csrf/`).
- Visitors get an `anon_id` cookie (set by the backend) used for read / visit counting: 32 random hex characters, HttpOnly, SameSite=Lax, kept 1 year. It is set the first time a chapter is opened or `POST /stats/visit/` is called; a malformed value is replaced.

### Time
- Every datetime in responses is **UTC, ISO 8601** with `Z`: `"2026-12-07T13:00:00Z"`. The frontend displays it in UTC+7.
- Schedule inputs are **relative to now in UTC+7**: `{"day_offset": 1, "hour": 20, "minute": 0}` = tomorrow 20:00 Bangkok time. The backend converts to UTC.

### Pagination
List endpoints accept `?page=1&page_size=20` (default 20, max `page_size` = 50; larger values are capped) and return the shape below. `next` / `previous` are relative paths:
```json
{
  "count": 134,
  "next": "/api/v1/novels/?page=2",
  "previous": null,
  "results": []
}
```

### Errors
Every error has the same shape:
```json
{
  "error": {
    "code": "TAG_COOLDOWN",
    "message": "Tags can be changed again after the cooldown.",
    "details": { "next_tag_change_at": "2026-12-14T09:00:00Z" }
  }
}
```

| HTTP | code | When |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Invalid body; `details` maps field → list of messages |
| 400 | `SCHEDULE_OUT_OF_RANGE` | Publish time outside now → +3 days, or invalid interval |
| 400 | `BATCH_TOO_LARGE` | FIXED_INTERVAL batch with more than 7 chapters |
| 401 | `NOT_AUTHENTICATED` | Not signed in → frontend sends user to Google sign-in |
| 403 | `PERMISSION_DENIED` | Generic: not allowed |
| 403 | `WRITER_ROLE_REQUIRED` | Needs `active_role = WRITER` |
| 403 | `NOT_OWNER` | Not the owner of the novel / chapter / comment |
| 403 | `ADMIN_REQUIRED` | Needs `is_admin = true` |
| 403 | `ACCOUNT_BANNED` | Site-wide ban; `details.expires_at` (null = permanent) |
| 403 | `NOVEL_BANNED_FOR_USER` | Per-novel ban; `details.expires_at` |
| 403 | `AGE_CONFIRMATION_REQUIRED` | 18+ novel and user has not confirmed age |
| 404 | `NOT_FOUND` | Does not exist, or hidden (banned / deleted / not yet published) |
| 409 | `TAG_COOLDOWN` | Tag change within 7 days; `details.next_tag_change_at` |
| 409 | `EMAIL_BLOCKED` | Sign-up with a blocklisted email |
| 409 | `RESTORE_EXPIRED` | Restoring a deleted novel / chapter more than 72 h after deletion; `details.restore_until` |
| 409 | `CHAPTER_NUMBER_TAKEN` | Chapter number already used in this novel (req_032); `details.number` |
| 409 | `BATCH_IN_PREVIEW` | Reordering while a Mode 2 upload of the novel is in preview (req_032) |
| 409 | `REPORT_ALREADY_OPEN` | The user already has an OPEN report on this item (req_024) |
| 409 | `REPORT_NOT_OPEN` | Resolving a report that is already RESOLVED / DISMISSED (req_024) |
| 413 | `FILE_TOO_LARGE` | Image > 5 MB or > 40 megapixels, cover > 2 MB, chapter file (Mode 2) > 2 MB |
| 415 | `UNSUPPORTED_FILE_TYPE` | Not JPG/PNG/WebP (images; the file content is checked, not the name) or not a readable `.txt` (UTF-8) / `.docx` (chapters) |
| 429 | `THROTTLED` | Rate limit hit (guests 120/min per IP, or `DJANGO_THROTTLE_ANON` for test stacks; signed-in users 300/min per user; also per user: posting / editing comments 5/min, like / unlike 30/min, reports 10/hour, `PATCH /me/` 10/hour); `details.retry_after` (seconds) and `Retry-After` header |
| 500 | `INTERNAL_ERROR` | Unexpected server error; never contains internal details |

- `VALIDATION_ERROR` with a non-field error puts it under `details.non_field_errors`.
- Other framework errors keep the same shape with DRF's code in upper case, e.g. 405 `METHOD_NOT_ALLOWED`, 415 `UNSUPPORTED_MEDIA_TYPE` (wrong `Content-Type`).
- A missing CSRF token gives 403 `PERMISSION_DENIED`.
- Unknown URLs under `/api/` return 404 `NOT_FOUND` in this shape.

### Security (req_028)
- Rate limits apply to every endpoint except `/health/` (see 429 above). DRF checks sign-in and permissions **before** rate limits, so requests already rejected with 401 / 403 are not counted (they are still logged).
- Responses carry `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` and `Cross-Origin-Opener-Policy: same-origin`.
- JSON only: there is no browsable API, and requests with `Accept: text/html` still get JSON.
- No CORS: the API is same-origin only (served through nginx).

### Auth column legend
`Public` = anyone · `User` = signed in · `Writer` = signed in with `active_role = WRITER` · `Owner` = Writer who owns the resource · `Admin` = `is_admin = true`.

---

## 2. Shared Objects

### UserPublic
```json
{ "id": 5, "display_name": "Tawan", "avatar_url": "https://lh3.googleusercontent.com/..." }
```

### Me
```json
{
  "id": 5,
  "email": "tawan@gmail.com",
  "display_name": "Tawan",
  "avatar_url": "https://lh3.googleusercontent.com/...",
  "active_role": "WRITER",
  "is_admin": false,
  "theme": "SYSTEM",
  "age_confirmed": false,
  "date_joined": "2026-12-01T03:00:00Z"
}
```

### Tag
```json
{ "id": 1, "name": "romance", "slug": "romance" }
```

### NovelCard (used in lists)
```json
{
  "id": 12,
  "title": "Dark Magic Academy",
  "cover_url": "/media/covers/12-3fa9c1d2.webp",
  "author_name": "Mira",
  "writer": { "id": 5, "display_name": "Tawan", "avatar_url": "..." },
  "type": "TRANSLATED",
  "status": "ONGOING",
  "rating": "GENERAL",
  "tags": [{ "id": 1, "name": "romance", "slug": "romance" }],
  "total_reads": 15230,
  "total_likes": 842,
  "last_published_at": "2026-12-07T11:30:00Z"
}
```
`cover_url` is always set; it points to the placeholder cover (`/static/placeholder-cover.webp`) when the novel has none. Uploaded files under `/media/` are served by nginx, not by the API.

### NovelDetail
NovelCard fields, plus:
```json
{
  "synopsis": "A boy with no magic enrolls in...",
  "illustrator": "Kei",
  "original_title": "暗黒魔法学院",
  "original_language": "Japanese",
  "translator": "Tawan",
  "related_links": [{ "id": 3, "label": "Original (Syosetu)", "url": "https://..." }],
  "chapter_count": 48,
  "tags_changed_at": "2026-12-01T09:00:00Z",
  "next_tag_change_at": "2026-12-08T09:00:00Z",
  "is_liked": true,
  "is_owner": false,
  "created_at": "2026-10-01T02:00:00Z",
  "updated_at": "2026-12-07T11:30:00Z"
}
```
- `original_title`, `original_language`, `translator` are `null` when `type = ORIGINAL`.
- `is_liked` is `null` for guests, `true` / `false` for the signed-in user.
- `tags_changed_at` / `next_tag_change_at` are returned only when `is_owner = true` (otherwise `null`).
- `next_chapter_number` (req_032): the default number for the next new chapter (e.g. `"3"`); returned only when `is_owner = true` (otherwise `null`).

### ChapterListItem
```json
{
  "id": 301,
  "position": 12,
  "number": "12",
  "title": "Chapter 12 — The Exam",
  "status": "PUBLISHED",
  "publish_at": null,
  "published_at": "2026-12-07T11:30:00Z",
  "is_read": true
}
```
`is_read` (req_007): the viewer has opened this chapter before (a `ChapterRead` row: by user when signed in, by the `anon_id` cookie for guests; never set by this request). `false` for a guest without an `anon_id` cookie.

### ChapterDetail
```json
{
  "id": 301,
  "novel": { "id": 12, "title": "Dark Magic Academy", "rating": "GENERAL" },
  "position": 12,
  "number": "12",
  "title": "Chapter 12 — The Exam",
  "content_html": "<p>The hall was silent...</p><img src=\"/media/chapters/88.webp\" data-image-id=\"88\">",
  "status": "PUBLISHED",
  "publish_at": null,
  "published_at": "2026-12-07T11:30:00Z",
  "previous": { "id": 300, "title": "Chapter 11 — Arrival" },
  "next": null,
  "is_owner": false
}
```
`position` = reading order (internal); `number` = the chapter number readers see (req_032), a decimal **string** without trailing zeros (`"12"`, `"1.1"`). Clients may send it as a JSON number or string.
`content_html` is sanitized by the backend (only `p`, `br`, `strong`, `em`, `u`, `h2`, `h3`, `blockquote`, `hr`, `img` with images from this site).

### Comment
```json
{
  "id": 77,
  "chapter_id": 301,
  "user": { "id": 9, "display_name": "Ploy", "avatar_url": "..." },
  "body": "Great chapter!",
  "is_edited": false,
  "is_deleted": false,
  "created_at": "2026-12-07T12:00:00Z",
  "updated_at": "2026-12-07T12:00:00Z",
  "can_edit": false,
  "can_delete": false
}
```
When `is_deleted = true`, `body` is `null` (UI shows "Comment deleted").

### Schedule (input)
```json
{ "mode": "NOW" }
{ "mode": "DRAFT" }
{ "mode": "SCHEDULE", "day_offset": 1, "hour": 20, "minute": 0 }
```
- `day_offset` 0–3, `hour` 0–23, `minute` 0–59, interpreted in UTC+7. Must be in the future and ≤ now + 3 days.

---

## 3. Auth & Account — `accounts`

| Method | Path | Auth | req |
|---|---|---|---|
| GET | `/auth/csrf/` | Public | — |
| GET | `/auth/google/login/?next=<path>` | Public | 002 |
| GET | `/auth/google/login/callback/` | Public (Google only) | 002 |
| POST | `/auth/logout/` | User | 002 |
| GET | `/me/` | User | 002 |
| PATCH | `/me/` | User | 026 |
| POST | `/me/role/` | User | 003 |
| POST | `/me/age-confirmation/` | User | 025 |

### GET `/auth/csrf/`
Sets the `csrftoken` cookie. → **204** (no body)

### GET `/auth/google/login/?next=/novels/12`
**Browser navigation, not `fetch`.** **302** to Google (account chooser); after success redirects back to `next` (must be a relative path on this site such as `/novels/12`, otherwise `/`).
- New user → account created with `active_role = READER`, `display_name` and `avatar_url` from Google, no usable password.
- Google email already used by an account → signs into that account (no duplicate).
- User cancels at Google → redirects to `/signin?error=cancelled`; any other failure (bad / expired state, Google error) → `/signin?error=failed`.
- Site-wide banned user → redirects to `/banned?until=<ISO datetime or "permanent">`.
- Blocklisted email on sign-up → redirects to `/banned?reason=email_blocked`.

### GET `/auth/google/login/callback/`
Google redirects the browser here (`?code=…&state=…`). Never called by the frontend. Register this exact URL as an authorized redirect URI in the Google Cloud OAuth client, e.g. `http://localhost:8080/api/v1/auth/google/login/callback/`.

### POST `/auth/logout/`
→ **204** · **401** `NOT_AUTHENTICATED` (guest)

### GET `/me/`
→ **200** `Me` · **401** `NOT_AUTHENTICATED` (guest) · **403** `ACCOUNT_BANNED`

Every API request from a site-banned user (any endpoint) ends their session and returns **403** `ACCOUNT_BANNED` with `details.expires_at`; the SPA then shows `/banned?until=…`.

### PATCH `/me/`
```json
{ "display_name": "Tawan T.", "theme": "DARK" }
```
All fields optional. Only `display_name` and `theme` can be changed; other fields (`email`, `active_role`, `is_admin`, …) are ignored. → **200** `Me` · **400** `VALIDATION_ERROR`
`display_name` (req_031): plain text, 1–50 characters after trimming spaces (stored trimmed); empty, only spaces or longer → **400** `VALIDATION_ERROR` with `details.display_name`.

### POST `/me/role/`
```json
{ "role": "WRITER" }
```
`role`: `READER` or `WRITER`. → **200** `Me` · **400** `VALIDATION_ERROR` (any other value, e.g. `ADMIN`) · **401** guest

### POST `/me/age-confirmation/`
No body. Sets `age_confirmed = true`. → **200** `Me`
(Guests store the confirmation in the browser; the backend lets guests read 18+ chapters only with header `X-Age-Confirmed: 1`.)

---

## 4. Home — `stats`

### GET `/home/` · Public · req 008
```json
{
  "recently_updated": [ /* NovelCard, max 20 */ ],
  "recommended": {
    "most_liked": [ /* NovelCard, max 5 */ ],
    "most_read":  [ /* NovelCard, max 5, never in most_liked */ ]
  },
  "liked_recently_updated": [ /* NovelCard, max 10 */ ]
}
```
`liked_recently_updated` is `null` for guests.
> Only visible novels with at least one published chapter. `recommended` comes from an hourly snapshot (`stats.jobs.recompute_recommendations`), so new likes / reads show up after the next recompute; novels hidden since the snapshot are skipped. Each group is ranked by the last 30 days and filled from all-time totals when fewer than 5 novels qualify; ties → most recent `last_published_at`. 18+ novels are excluded from `recommended` unless the user has confirmed age. `liked_recently_updated`: the user's liked novels, newest `last_published_at` first.

### POST `/stats/visit/` · Public · req 019
Called once when the SPA loads. Records one `SiteVisit` per visitor per day. No body. → **204**

---

## 5. Novels — `novels`

| Method | Path | Auth | req |
|---|---|---|---|
| GET | `/novels/` | Public | 015, 016, 020 |
| POST | `/novels/` | Writer | 003 |
| GET | `/novels/{id}/` | Public | 007 |
| PATCH | `/novels/{id}/` | Owner | 009 |
| DELETE | `/novels/{id}/` | Owner | 009 |
| POST | `/novels/{id}/restore/` | Owner | 029 |
| PUT | `/novels/{id}/cover/` | Owner | 011 |
| DELETE | `/novels/{id}/cover/` | Owner | 011 |
| PUT | `/novels/{id}/tags/` | Owner | 020 |
| GET | `/novels/{id}/chapters/` | Public | 007 |
| GET | `/tags/` | Public | 020 |
| GET | `/writers/{id}/` | Public | 016 |

### GET `/novels/`
Query params (all optional):

| Param | Example | Meaning |
|---|---|---|
| `q` | `dark magic` / `ระบบเวทมนตร์` | Title search (word-based, PyThaiNLP for Thai), at most 200 characters |
| `tags` | `romance,drama` | Tag slugs; novel must have **all** listed tags |
| `writer` | `5` | Only this writer's novels |
| `type` | `TRANSLATED` | ORIGINAL / TRANSLATED |
| `status` | `COMPLETED` | ONGOING / COMPLETED |
| `sort` | `recent` | `relevance` (default when `q` is set), `recent` (default otherwise), `likes`, `reads` |

→ **200** paginated `NovelCard`. Ranking with `q`: more matched words first, then words in the same order and closer together. · **400** `VALIDATION_ERROR` (unknown `type` / `status` / `sort`, non-numeric `writer`, more than 10 `tags`, `q` over 200 characters, `sort=relevance` without `q`)
- Lists only novels readers can see (not deleted / banned, writer not site-banned). An unknown tag slug gives an empty list, not an error.
- `recent` = newest published chapter first; novels with no published chapter come last (newest created first). Ties are broken by id.
- Search (req_015): `q` and every title are split into words the same way (lower case, punctuation dropped, Thai segmented with PyThaiNLP `newmm`); titles are split when the novel is saved (`title_tokens`). A novel matches if its title has **any** query word; other filters still apply. A `q` with no words (only spaces / punctuation) means no search.
- `relevance` looks at the 500 most recent matches only (`recent` order), then ranks them: more matched words → more neighbouring query words in the same order → shortest stretch of the title holding them; ties stay in `recent` order. `q` with `sort=likes` / `reads` / `recent` lists every match in that order.

### POST `/novels/`
```json
{
  "title": "Dark Magic Academy",
  "synopsis": "A boy with no magic enrolls in...",
  "type": "TRANSLATED",
  "status": "ONGOING",
  "rating": "GENERAL",
  "author_name": "Mira",
  "illustrator": "Kei",
  "original_title": "暗黒魔法学院",
  "original_language": "Japanese",
  "translator": "Tawan",
  "related_links": [{ "label": "Original (Syosetu)", "url": "https://..." }],
  "tag_ids": [1, 4]
}
```
- Required: `title`, `type`, `status`, `rating`, `author_name`.
- Limits: `title` ≤ 200, `author_name` ≤ 200, `synopsis` ≤ 5000 characters; at most 10 `related_links`, each `url` must be `http://` or `https://`.
- `original_*` / `translator` only accepted when `type = TRANSLATED` (`translator` defaults to the writer's `display_name`).
- Tags set here do **not** start the 7-day cooldown.

- `tag_ids` must exist (unknown id → 400). `writer`, counters and `state` are read-only.

→ **201** `NovelDetail` · **400** `VALIDATION_ERROR` · **401** guest · **403** `WRITER_ROLE_REQUIRED`

### GET `/novels/{id}/`
→ **200** `NovelDetail` · **404** (also when `state` is BANNED / DELETED) · **403** `NOVEL_BANNED_FOR_USER`

### PATCH `/novels/{id}/`
Same fields as POST except `tag_ids` (use `/tags/`; sending it → 400). All optional. `related_links`, if sent, replaces the whole list. Changing `type` to ORIGINAL clears the translated-only fields; changing it to TRANSLATED without a `translator` sets the writer's `display_name`.
The owner must be in the Writer role: an owner who switched back to Reader gets 403 `WRITER_ROLE_REQUIRED` (their novels stay public).
→ **200** `NovelDetail` · **401** guest · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` · **404**

### DELETE `/novels/{id}/`
→ **204** (soft delete: `state = DELETED`; all chapters become hidden; restorable for 72 h, req_029) · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER`

### POST `/novels/{id}/restore/` · Owner · req 029
No body. Brings back a novel the owner deleted less than 72 h ago, with its chapters (except ones deleted on their own before it).
→ **200** `NovelDetail` · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` / `NOVEL_BANNED_FOR_USER` · **404** (not deleted, or deleted by an admin) · **409** `RESTORE_EXPIRED` (`details.restore_until`)

### PUT `/novels/{id}/cover/`
`multipart/form-data`, field `file` (JPG/PNG/WebP, ≤ 2 MB). Stored as WebP, centre-cropped to 2:3 and scaled down to at most 600 × 900; metadata (EXIF / GPS) is removed. Every upload gets a new file name, so browsers never show a cached old cover; the old file is deleted.
```json
{ "cover_url": "/media/covers/12-3fa9c1d2.webp" }
```
→ **200** · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` · **404** · **413** `FILE_TOO_LARGE` · **415** `UNSUPPORTED_FILE_TYPE` (also when `file` is missing)

### DELETE `/novels/{id}/cover/`
→ **200** `{ "cover_url": "/static/placeholder-cover.webp" }` · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER`

### PUT `/novels/{id}/tags/`
```json
{ "tag_ids": [1, 3] }
```
Replaces the novel's tags (owner in Writer role). Tag ids must exist in the admin-managed list; `[]` removes all tags.
- A change sets `tags_changed_at` and blocks further changes on this novel for 7 days. Sending the set the novel already has is not a change: **200**, nothing moves (also during the cooldown).
```json
{
  "tags": [{ "id": 1, "name": "romance", "slug": "romance" }, { "id": 3, "name": "glue", "slug": "glue" }],
  "tags_changed_at": "2026-12-07T15:00:00Z",
  "next_tag_change_at": "2026-12-14T15:00:00Z"
}
```
→ **200** · **400** `VALIDATION_ERROR` (unknown tag id) · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` / `NOVEL_BANNED_FOR_USER` · **404** · **409** `TAG_COOLDOWN` (`details.next_tag_change_at`)

### GET `/novels/{id}/chapters/`
Query: `?include=all` (owner only; ignored for others) adds DRAFT and SCHEDULED chapters. Banned / deleted chapters are never listed, except:
`?include=deleted` (owner only; others get the normal list) returns **only** the chapters the owner deleted that can still be restored, each with extra `"deleted_at"` and `"restore_until"` (req_029).
→ **200** `ChapterListItem[]` (not paginated, ordered by `position`) · **404** novel hidden or missing

### GET `/tags/`
→ **200** `Tag[]` (not paginated, ordered by name). A fresh database has `romance`, `comedy`, `glue`, `drama`.

### GET `/writers/{id}/`
```json
{
  "writer": { "id": 5, "display_name": "Tawan", "avatar_url": "..." },
  "novel_count": 3,
  "total_likes": 1204,
  "joined_at": "2026-12-01T03:00:00Z"
}
```
Any active user has a writer page (a user with no novels gets `novel_count: 0`). `novel_count` and `total_likes` count visible novels only (not banned / deleted). The writer's novels: `GET /novels/?writer=5`. → **200** · **404** (unknown or deactivated user, or the user has an active site-wide ban)

---

## 6. Chapters — `chapters`

| Method | Path | Auth | req |
|---|---|---|---|
| POST | `/chapters/preview/` | Writer | 004 |
| POST | `/novels/{id}/chapters/` | Owner | 004, 022, 023 |
| PUT | `/novels/{id}/chapters/order/` | Owner | 032 |
| GET | `/chapters/{id}/` | Public | 006 |
| PATCH | `/chapters/{id}/` | Owner | 009, 022, 023 |
| DELETE | `/chapters/{id}/` | Owner | 009 |
| POST | `/chapters/{id}/restore/` | Owner | 029 |
| POST | `/images/` | Writer | 010 |

### POST `/chapters/preview/`
Mode 1 preview step. Nothing is saved.
```json
{ "title": "Chapter 12 — The Exam", "content_html": "<p>The hall was silent...</p>" }
```
→ **200** `{ "title": "...", "content_html": "<sanitized, exactly as it will be shown>" }`

### POST `/novels/{id}/chapters/`
Mode 1 Confirm.
```json
{
  "title": "Chapter 12 — The Exam",
  "content_html": "<p>The hall was silent...</p><img src=\"/media/chapters/88.webp\" data-image-id=\"88\">",
  "schedule": { "mode": "SCHEDULE", "day_offset": 0, "hour": 20, "minute": 0 }
}
```
`number` (optional, req_032): `0`–`99999.99`, at most 2 decimals; default = next run number (highest number in the novel, rounded down, + 1). Duplicate in the novel → **409** `CHAPTER_NUMBER_TAKEN`. `PATCH /chapters/{id}/` accepts `number` with the same rules.
`schedule.mode`: `NOW` → PUBLISHED, `SCHEDULE` → SCHEDULED, `DRAFT` → DRAFT. New chapter gets the next `position` (positions are never reused, also after a delete). `schedule` is optional and defaults to `NOW`.
> **Phase 1:** only `NOW` is accepted; `SCHEDULE` / `DRAFT` → 400 `VALIDATION_ERROR` (`details.schedule`) until req_022 / req_023 (Phase 5).
- Limits: `title` ≤ 300, `content_html` ≤ 200 000 characters before sanitising; content that is empty after sanitising → 400 `VALIDATION_ERROR`.
→ **201** `ChapterDetail` · **400** `SCHEDULE_OUT_OF_RANGE` · **403** `NOT_OWNER`

### PUT `/novels/{id}/chapters/order/` · Owner · req 032
Save the reading order of all the novel's chapters (published, scheduled, drafts; not deleted). Either an explicit order:
```json
{ "chapter_ids": [300, 305, 301, 302] }
```
or sort by chapter number (ties keep their current order):
```json
{ "by": "NUMBER" }
```
`chapter_ids` must list every chapter of the novel exactly once. Chapters keep the same set of positions, reassigned in the new order. Numbers do not change.
→ **200** `ChapterListItem[]` in the new order (owner view, like `?include=all`) · **400** `VALIDATION_ERROR` (missing / extra / unknown ids, or both / neither of `chapter_ids` and `by`) · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` · **404** · **409** `BATCH_IN_PREVIEW`

### GET `/chapters/{id}/`
Returns the chapter and records one read (max once per viewer per chapter per 24 h).
→ **200** `ChapterDetail` · **404** (not visible / not yet published) · **403** `NOVEL_BANNED_FOR_USER` · **403** `AGE_CONFIRMATION_REQUIRED`
The owner can also open their own DRAFT / SCHEDULED chapters (no read is recorded).

### PATCH `/chapters/{id}/`
```json
{
  "title": "Chapter 12 — The Final Exam",
  "content_html": "<p>...</p>",
  "schedule": { "mode": "NOW" }
}
```
All fields optional. `schedule` is only allowed while the chapter is DRAFT or SCHEDULED (publish a draft, reschedule, or move back to draft).
→ **200** `ChapterDetail`

### DELETE `/chapters/{id}/`
→ **204** (soft delete; restorable for 72 h, req_029)

### POST `/chapters/{id}/restore/` · Owner · req 029
No body. If the chapter's number is now used by another chapter (req_032), it is restored as `number + 0.1`. If that is taken too, it tries `+ 0.2`, `+ 0.3` … and so on, and falls back to the next run number. The response then has `"renumbered_from": "<old number>"` (otherwise `null`) so the frontend can suggest editing it.
→ **200** `ChapterDetail` · **401** · **403** `WRITER_ROLE_REQUIRED` / `NOT_OWNER` / `NOVEL_BANNED_FOR_USER` · **404** (not deleted, deleted by an admin, or its novel is deleted / hidden) · **409** `RESTORE_EXPIRED` (`details.restore_until`)

### POST `/images/`
Upload an image for chapter content (before or while editing). `multipart/form-data`, field `file` (JPG/PNG/WebP, ≤ 5 MB, ≤ 40 megapixels). Stored re-encoded as WebP at its original size, without metadata (EXIF / GPS); `size_bytes` is the stored size.
```json
{ "id": 88, "url": "/media/chapters/5f0c9a1e2b7d4c36.webp", "width": 1200, "height": 800, "size_bytes": 245760 }
```
The editor inserts the image as its own paragraph; it is sent as `<img src="{url}" alt="">` in `content_html` (`data-image-id` is optional). Readers' browsers scale it down to the screen width.
→ **201** · **401** · **403** `WRITER_ROLE_REQUIRED` · **413** `FILE_TOO_LARGE` · **415** `UNSUPPORTED_FILE_TYPE`

---

## 7. Upload Batches (Mode 2) — `chapters`

| Method | Path | Auth | req |
|---|---|---|---|
| POST | `/novels/{id}/batches/` | Owner | 005 |
| GET | `/batches/{id}/` | Owner | 005 |
| PATCH | `/batches/{id}/` | Owner | 005 |
| PATCH | `/batches/{id}/chapters/{chapter_id}/` | Owner | 005 |
| POST | `/batches/{id}/confirm/` | Owner | 005, 022 |
| DELETE | `/batches/{id}/` | Owner | 005 |

### Batch object
```json
{
  "id": 14,
  "novel_id": 12,
  "status": "PREVIEW",
  "sort_mode": "UPLOAD_ORDER",
  "schedule_mode": null,
  "chapters": [
    {
      "id": 501,
      "position": 13,
      "number": "13",
      "file_name": "Chapter 13.docx",
      "title": "Chapter 13",
      "content_html": "<p>...</p>",
      "reviewed": false,
      "publish_at": null
    }
  ],
  "created_at": "2026-12-07T15:00:00Z"
}
```

### POST `/novels/{id}/batches/`
`multipart/form-data`, field `files` (repeat for each file; `.txt` or `.docx`). Title = file name without extension (≤ 300 characters), content = file text. Chapters keep the order the files were sent and get the next free positions of the novel.
- Limits: 1–50 files per request, each ≤ 2 MB. `.txt` must be UTF-8 (a BOM is fine).
- Conversion: every non-empty line (`.txt`) or paragraph (`.docx`) becomes one `<p>`; `.docx` formatting, images and tables are dropped. The result is sanitised like Mode 1.
- If any file is rejected, nothing is created.

→ **201** Batch · **400** `VALIDATION_ERROR` (`details.files`: no files, more than 50, or a file with no text) · **413** `FILE_TOO_LARGE` (`details.files`) · **415** `UNSUPPORTED_FILE_TYPE` (`details.files` lists the wrong-type or unreadable files) · **403** `NOT_OWNER`

> Batch endpoints below: **400** `VALIDATION_ERROR` when the batch is no longer `PREVIEW` (except `GET`); **403** `NOT_OWNER` for other writers; **404** when the novel is deleted.
> A Mode 1 chapter added while a batch is still in preview gets a position after the batch's chapters.

### GET `/batches/{id}/`
→ **200** Batch

### PATCH `/batches/{id}/`
Change order:
```json
{ "sort_mode": "ALPHABETICAL" }
{ "sort_mode": "MANUAL", "chapter_ids": [503, 501, 502] }
```
`ALPHABETICAL` = natural sort by file name (`Ch 2` before `Ch 10`, case-insensitive). `UPLOAD_ORDER` restores the original order. `MANUAL` needs `chapter_ids` = every chapter of the batch exactly once (otherwise 400). The batch's chapters swap positions and their numbers are run again in the new order (req_032); `chapters` is returned in the new order. → **200** Batch

### PATCH `/batches/{id}/chapters/{chapter_id}/`
Edit one chapter in the preview, or mark it checked:
```json
{ "title": "Chapter 13 — Rain", "content_html": "<p>...</p>", "reviewed": true, "number": "12.5" }
```
All fields optional; same limits and sanitising as Mode 1; `number` as in Mode 1 (unique in the novel, **409** `CHAPTER_NUMBER_TAKEN`). → **200** the chapter object

### POST `/batches/{id}/confirm/`
Publishes the batch. **Skip** in the UI calls this directly without reviewing the rest.
```json
{ "schedule": { "mode": "NOW" } }
{ "schedule": { "mode": "SAME_TIME", "day_offset": 1, "hour": 20, "minute": 0 } }
{ "schedule": { "mode": "FIXED_INTERVAL", "day_offset": 0, "hour": 17, "minute": 30, "interval_value": 1, "interval_unit": "DAY" } }
```
- `FIXED_INTERVAL`: max 7 chapters; `interval_unit` = `MINUTE` | `HOUR` | `DAY`; `interval_value` 1–2880 / 1–48 / 1–2 respectively. The +3-day limit applies to the first chapter only.

→ **200** Batch with `status = CONFIRMED` and each chapter's `publish_at` · **400** `SCHEDULE_OUT_OF_RANGE` / `BATCH_TOO_LARGE`
> **Phase 2:** only `NOW` (also the default when `schedule` is left out); `SAME_TIME` / `FIXED_INTERVAL` → 400 `VALIDATION_ERROR` (`details.schedule`) until req_022 (Phase 5). Every chapter is published at once, in the shown order.

### DELETE `/batches/{id}/`
Cancel; deletes the batch's draft chapters and sets `status = CANCELLED`. Only while `status = PREVIEW` (otherwise 400). → **204**

---

## 8. Likes & Comments — `social`

| Method | Path | Auth | req |
|---|---|---|---|
| PUT | `/novels/{id}/like/` | User | 012 |
| DELETE | `/novels/{id}/like/` | User | 012 |
| GET | `/me/likes/` | User | 021 |
| GET | `/chapters/{id}/comments/` | Public | 012 |
| POST | `/chapters/{id}/comments/` | User | 012 |
| PATCH | `/comments/{id}/` | User (author) | 018 |
| DELETE | `/comments/{id}/` | User (author) or Admin | 018 |

### PUT / DELETE `/novels/{id}/like/`
No body. Idempotent.
```json
{ "is_liked": true, "total_likes": 843 }
```
→ **200** · **401** `NOT_AUTHENTICATED` (frontend → `/signin?next=/novels/{id}` → Google sign-in) · **403** `NOVEL_BANNED_FOR_USER` · **404** (novel banned / deleted)

### GET `/me/likes/`
→ **200** paginated `NovelCard`, most recently updated first (`last_published_at`, novels without a published chapter last). Banned / deleted novels and novels of site-banned writers are left out. · **401**

### GET `/chapters/{id}/comments/`
→ **200** paginated `Comment`, oldest first (deleted comments stay in the list with `body = null`) · **404** (chapter not published, banned or deleted)

### POST `/chapters/{id}/comments/`
```json
{ "body": "Great chapter!" }
```
`body`: plain text, 1–2000 characters after trimming spaces (HTML is kept as text, never rendered). → **201** `Comment` · **400** `VALIDATION_ERROR` · **401** · **403** `NOVEL_BANNED_FOR_USER` · **404** (as for GET)

### PATCH `/comments/{id}/`
```json
{ "body": "Great chapter!! (edited)" }
```
`body`: same rules as posting (plain text, 1–2000 characters after trimming). Only the author can edit (admins can delete, not edit). Sending the same text again changes nothing (`is_edited` stays as it was). Counts toward the `comment` rate limit (5 per minute per user); deleting does not. No edit history is kept.
→ **200** `Comment` (`is_edited = true`) · **400** `VALIDATION_ERROR` · **401** · **403** `NOT_OWNER` / `NOVEL_BANNED_FOR_USER` · **404** (unknown or deleted comment; chapter no longer readable) · **429**

### DELETE `/comments/{id}/`
→ **204** (soft delete; deleting again also → 204) · **403** `NOT_OWNER` (neither the author nor an admin) · **404**

---

## 9. Reports — `moderation`

### POST `/reports/` · User · req 024
```json
{ "target_type": "CHAPTER", "target_id": 301, "reason": "Copied from another site" }
```
→ **201** `{ "id": 40, "status": "OPEN", "created_at": "2026-12-07T15:10:00Z" }`

- `target_type`: `NOVEL`, `CHAPTER` or `COMMENT`. The target must be one the reporter can see (a visible novel, a published chapter readers can open, a comment that is not deleted and whose author is not site-banned); otherwise → **400** `VALIDATION_ERROR`, the same as an unknown id.
- `reason`: 1–500 characters after trimming.
- One OPEN report per user per item: a second one → **409** `REPORT_ALREADY_OPEN`. After an admin resolves or dismisses it the user can report the item again.
- At most 10 reports per hour per user (`report` rate) → **429** `THROTTLED`.

→ **400** `VALIDATION_ERROR` · **401** · **409** `REPORT_ALREADY_OPEN` · **429**

---

## 10. Writer Dashboard — `novels` / `chapters`

| Method | Path | Auth | req |
|---|---|---|---|
| GET | `/me/novels/` | Writer | 017 |
| GET | `/me/chapters/?status=SCHEDULED` | Writer | 017, 022, 023 |

### GET `/me/novels/`
The writer's own novels (not deleted), most recently changed first.
`?deleted=true` instead lists the novels the writer deleted that can still be restored (req_029), most recently deleted first, each with extra `"deleted_at"` and `"restore_until"`.
→ **200** paginated `NovelCard`, each with extra `"draft_count": 2, "scheduled_count": 1` · **401** · **403** `WRITER_ROLE_REQUIRED`
`draft_count` counts saved drafts only (req_023), not chapters waiting in a Mode 2 preview.

### GET `/me/chapters/?status=DRAFT|SCHEDULED`
→ **200** paginated `ChapterListItem`, each with extra `"novel": { "id": 12, "title": "..." }`

---

## 11. Admin — `moderation` / `stats`

All endpoints require **Admin** (`403 ADMIN_REQUIRED` otherwise).

| Method | Path | req |
|---|---|---|
| GET | `/admin/users/` | 017 |
| POST | `/admin/novels/{id}/ban/` | 013 |
| POST | `/admin/novels/{id}/unban/` | 013 |
| DELETE | `/admin/novels/{id}/` | 013 |
| POST | `/admin/chapters/{id}/ban/` | 013 |
| POST | `/admin/chapters/{id}/unban/` | 013 |
| DELETE | `/admin/chapters/{id}/` | 013 |
| GET | `/admin/bans/` | 013 |
| POST | `/admin/bans/` | 013 |
| POST | `/admin/bans/{id}/lift/` | 013 |
| POST | `/admin/tags/` | 020 |
| DELETE | `/admin/tags/{id}/` | 020 |
| GET | `/admin/reports/` | 024 |
| POST | `/admin/reports/{id}/resolve/` | 024 |
| GET | `/admin/banned-content/` | 013, 024 |
| GET | `/admin/stats/traffic/` | 019 |
| GET | `/admin/stats/users/` | 019 |

Admins delete comments with `DELETE /comments/{id}/`.

### GET `/admin/users/?q=tawan&role=WRITER&banned=true`
```json
{
  "count": 1, "next": null, "previous": null,
  "results": [{
    "id": 5,
    "email": "tawan@gmail.com",
    "display_name": "Tawan",
    "active_role": "WRITER",
    "is_admin": false,
    "date_joined": "2026-12-01T03:00:00Z",
    "active_site_ban": null
  }]
}
```
`q` matches email or display name (case-insensitive). `role`: `READER` / `WRITER` (non-admins in that active role) or `ADMIN`. `banned`: `true` / `false` = has / has no active SITE ban. Newest first. `active_site_ban` is `null` or `{ "id": 9, "reason": "Spam", "expires_at": "2026-12-14T15:20:00Z" }` (the SITE ban that ends last; `expires_at = null` = permanent). The UI shows `email` with a copy button.

### POST `/admin/novels/{id}/ban/` (same for chapters)
```json
{ "reason": "Plagiarism" }
```
→ **200** `{ "id": 12, "state": "BANNED" }`

### POST `/admin/novels/{id}/unban/` (same for chapters)
→ **200** `{ "id": 12, "state": "ACTIVE" }`

### DELETE `/admin/novels/{id}/` (same for chapters)
→ **204** (`state = DELETED`)

Ban / unban work on any novel or chapter that is not DELETED (a deleted one → **404**, so it cannot be brought back by unban). DELETE also works on content its writer already deleted: after an admin deletion the writer can no longer restore it (req_029). Banning again is allowed and changes nothing. Each action is written to the security log.

### Ban object
```json
{
  "id": 9,
  "user": { "id": 21, "display_name": "Spammer", "avatar_url": "..." },
  "user_email": "spam@gmail.com",
  "scope": "NOVEL",
  "novel": { "id": 12, "title": "Dark Magic Academy" },
  "reason": "Harassment in comments",
  "created_by": { "id": 1, "display_name": "Admin", "avatar_url": "..." },
  "created_at": "2026-12-07T15:20:00Z",
  "expires_at": "2026-12-14T15:20:00Z",
  "lifted_at": null,
  "is_active": true
}
```
`novel` is `null` when `scope = SITE`. `expires_at = null` = permanent.

### GET `/admin/bans/?active=true&user_id=21&scope=SITE`
→ **200** paginated Ban

### POST `/admin/bans/`
```json
{ "user_id": 21, "scope": "SITE", "novel_id": null, "reason": "Spam", "duration_days": 30 }
```
- `scope = NOVEL` requires `novel_id`; `scope = SITE` requires `novel_id = null`.
- `duration_days`: 1–36500, or `null` = permanent. `reason`: optional, max 500 characters.
- `scope = SITE` also signs the user out (on their next request) and blocklists their email until the longest active SITE ban ends.
- Admins cannot be banned, and an admin cannot ban themselves.
- A ban stops counting the moment `expires_at` passes (no job needs to run first).

→ **201** Ban · **400** `VALIDATION_ERROR` (unknown user / novel, admin or self, scope / `novel_id` mismatch, bad duration)

### POST `/admin/bans/{id}/lift/`
No body. Lifting a SITE ban removes the email from the blocklist. → **200** Ban (`is_active = false`)

### POST `/admin/tags/`
```json
{ "name": "fantasy" }
```
The name is trimmed, inner spaces collapsed and lower-cased (max 50); `slug` is made from it (words joined by `-`, Thai kept). → **201** `Tag` · **400** `VALIDATION_ERROR` (duplicate name or slug, no letters / numbers)

### DELETE `/admin/tags/{id}/`
Removes the tag from all novels. → **204**

### GET `/admin/reports/?status=OPEN&target_type=COMMENT`
Newest first. Filters are optional. Each report shows its target as it is now, whoever can see it: `target_state` is `ACTIVE`, `BANNED` or `DELETED` (a deleted comment, or a target that no longer exists, is `DELETED`); `target_link` gives `novel_id` / `chapter_id` (null when not applicable or gone) so the UI can link to the content and call ban / unban / delete.
```json
{
  "count": 1, "next": null, "previous": null,
  "results": [{
    "id": 40,
    "reporter": { "id": 9, "display_name": "Ploy", "avatar_url": "..." },
    "target_type": "CHAPTER",
    "target_id": 301,
    "target_preview": "Chapter 12 — The Exam (Dark Magic Academy)",
    "target_state": "ACTIVE",
    "target_link": { "novel_id": 12, "chapter_id": 301 },
    "reason": "Copied from another site",
    "status": "OPEN",
    "created_at": "2026-12-07T15:10:00Z",
    "resolved_at": null
  }]
}
```

### POST `/admin/reports/{id}/resolve/`
```json
{ "status": "RESOLVED" }
```
`status`: `RESOLVED` or `DISMISSED`. Taking action (ban, delete) is a separate call. → **200** report object · **400** `VALIDATION_ERROR` · **404** · **409** `REPORT_NOT_OPEN` (already resolved / dismissed). Written to the security log.

### GET `/admin/banned-content/?type=NOVEL`
Novels (`type=NOVEL`, the default) or chapters (`type=CHAPTER`) whose `state` is `BANNED`, most recently changed first, so an admin can unban them (banned content is 404 for admins too). Deleted items are not listed.
```json
{
  "count": 1, "next": null, "previous": null,
  "results": [{
    "type": "CHAPTER",
    "id": 301,
    "title": "Chapter 12 — The Exam",
    "novel": { "id": 12, "title": "Dark Magic Academy" },
    "writer": { "id": 5, "display_name": "Tawan", "avatar_url": "..." },
    "updated_at": "2026-12-07T15:20:00Z"
  }]
}
```
`novel` is `null` when `type = NOVEL`. Unban with `POST /admin/novels/{id}/unban/` or `/admin/chapters/{id}/unban/`.

### GET `/admin/stats/traffic/?period=day&from=2026-12-01&to=2026-12-07`
`period`: `day` | `week` | `month`. `from` / `to` are dates in UTC+7.
```json
{
  "period": "day",
  "points": [
    { "start": "2026-12-01", "visits": 1520, "unique_visitors": 980 },
    { "start": "2026-12-02", "visits": 1610, "unique_visitors": 1012 }
  ]
}
```

### GET `/admin/stats/users/`
```json
{ "total": 5230, "readers": 4890, "writers": 335, "admins": 5, "site_banned": 12 }
```
`readers` / `writers` count the current `active_role`; admins are counted separately.

---

## 12. Health

### GET `/health/` · Public
→ **200** `{ "status": "ok" }`
No authentication. Used by CI to wait for the stack (`/api/v1/health/`).
