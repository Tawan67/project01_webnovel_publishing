# Test Cases — SpiralNovel (Web Novel Publishing Platform)

Based on PRD v0.9, `API_SPEC.md` and `DB_DIAGRAM.md`. Every requirement (req_001–req_030) has test cases here.
A requirement is **done** only when all of its test cases are implemented and pass in CI (see `CLAUDE.md` → Testing).

## Legend

| Level | Meaning | Tool |
|---|---|---|
| **U** | Unit — model, service, helper; or a React component | Django `TestCase`; Vitest + Testing Library |
| **A** | API — HTTP request → response / DB state | Django `TestCase` + DRF `APIClient` |
| **E** | End-to-end — real browser on the full stack | Playwright (`e2e/`) |
| **M** | Manual check | — |

- **TC id:** `TC-<req>-<nn>`, e.g. `TC-012-03`. Global conventions use `TC-G-<nn>`.
- **Backend test name:** `test_tc_<req>_<nn>_<short_description>`, e.g. `test_tc_012_03_unlike_decrements_total`.
- **Vitest / Playwright test title:** starts with the TC id, e.g. `"TC-010-05 chapter image never wider than the screen"`.
- **Phase:** from `ROADMAP.md` — write the tests in the same phase as the feature.
- Unless stated, "user" = signed-in Reader, "writer" = signed-in user with `active_role = WRITER`, "owner" = writer who owns the novel, "admin" = `is_admin = true`.

## Summary

| req_id | Title | Phase |
|---|---|---|
| G | Global conventions | 1 (TC-G-02: 5, with scheduling) |
| 001 | Web novel publishing website | 1 |
| 002 | Google OAuth 2.0 sign-in + redirect back | 1 |
| 003 | Role switch; writer creates novels & chapters | 1 |
| 004 | Mode 1 editor + preview | 1 (images: 2) |
| 005 | Mode 2 multi-file upload | 2 |
| 006 | Chapter reader page | 1 |
| 007 | Novel info page | 1 |
| 008 | Home page | 1 / 3 |
| 009 | Edit & delete own novels and chapters | 1 |
| 010 | Images inside chapters | 2 |
| 011 | Novel cover image | 2 |
| 012 | Like & comment | 3 (TC-012-07 with bans, Phase 3 PR 2) |
| 013 | Admin moderation & bans | 3 (+ background jobs, TC-JOB) |
| 014 | Extensibility (API-first, versioned, modular) | 1 |
| 015 | Search | 4 |
| 016 | Writer info page | 4 |
| 017 | Additional pages | 1–5 |
| 018 | Edit & delete comments | 4 (delete — TC-018-02 DELETE, 03, 04: 3) |
| 019 | Admin statistics | 3 (recording) / 5 |
| 020 | Tags & tag filter | 3 (admin list) / 4 |
| 021 | Liked novels list | 4 |
| 022 | Scheduled publishing | 5 |
| 023 | Chapter drafts | 5 |
| 024 | Report content | 4 |
| 025 | Content rating 18+ | 5 |
| 026 | Dark / Light theme | 5 |
| 027 | Discourage copying | 5 |
| 028 | Security baseline (OWASP Top 10:2025) | 1 (applies to all later phases) |
| 029 | Restore deleted novel / chapter within 3 days | 3 |
| 030 | Responsive layout (mobile to desktop) | 3 (applies to all later pages) |
| 031 | Profile page | 4 |
| 032 | Chapter numbers & reordering | 5 |

---

## Global conventions

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-G-01 | A | Any response containing a datetime | Value is ISO 8601 UTC ending in `Z` |
| TC-G-02 | U | Convert schedule input `day_offset=0, hour=20, minute=0` (UTC+7) at a fixed "now" (Phase 5, req_022) | Stored as 13:00 UTC the same day |
| TC-G-03 | E | Chapter published at `2026-12-07T13:00:00Z` | Frontend shows 7 Dec 2026, 20:00 |
| TC-G-04 | A | `POST` / `PATCH` / `DELETE` without `X-CSRFToken` while signed in | 403 |
| TC-G-05 | U | Scan frontend `src/` (not tests) and `index.html` for Tailwind palette colour classes (`slate-*`, `red-*`, `white`, …) | None: only the semantic colour tokens from `src/index.css` (so a theme changes only that file, req_026) |
| TC-G-06 | U | Compute contrast of the theme's text / background pairs (`fg*`, `brand-*`, status text on `surface`, `canvas`, `surface-muted`, badges, `on-brand`) and control borders (`line-strong`, `danger-300`, `danger-500`, focus ring) from `src/index.css` | Text ≥ 4.5:1, borders ≥ 3:1 (WCAG AA, DESIGN.md §2.1) |

---

## req_001 — Web novel publishing website

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-001-01 | A | Guest `GET /novels/{id}/` for an active novel | 200, `NovelDetail` |
| TC-001-02 | A | Guest `GET /chapters/{id}/` for a published chapter | 200, `content_html` present |
| TC-001-03 | E | Writer creates a novel and publishes a chapter; then a guest opens Home | Novel appears in "Recently updated"; guest can open and read the chapter |

## req_002 — Sign-up / sign-in with Google OAuth 2.0 + redirect back

Google is always mocked in tests — never call real Google.

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-002-01 | A | `GET /auth/google/login/?next=/novels/12` | 302 to Google's authorization URL |
| TC-002-02 | A | Google callback for a new email | User created with that email, `active_role = READER`, no usable password |
| TC-002-03 | A | Google callback for an existing email | Signs into the existing account; no duplicate user |
| TC-002-04 | A | Callback after login started with `next=/novels/12` | Redirect to `/novels/12` |
| TC-002-05 | A | `next=https://evil.example.com` | Redirect to `/` (no open redirect) |
| TC-002-06 | A | `GET /me/` as guest / as signed-in user | 401 `NOT_AUTHENTICATED` / 200 `Me` with the Google email |
| TC-002-07 | A | `PATCH /me/` with a new `email` | Email unchanged |
| TC-002-08 | A | `POST /auth/logout/` then `GET /me/` | 204, then 401 |
| TC-002-09 | A | Try password login / password sign-up URLs | 404 (no password auth exists) |

## req_003 — Reader ⇄ Writer role switch; writer creates novels & chapters

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-003-01 | A | User `POST /me/role/ {"role":"WRITER"}`, then `READER` | `active_role` changes each time |
| TC-003-02 | A | `POST /me/role/ {"role":"ADMIN"}` | 400 `VALIDATION_ERROR`; `is_admin` unchanged |
| TC-003-03 | A | Guest `POST /me/role/` | 401 |
| TC-003-04 | A | Reader `POST /novels/` | 403 `WRITER_ROLE_REQUIRED` |
| TC-003-05 | A | Writer `POST /novels/` with required fields | 201; owner = the writer |
| TC-003-06 | A | Writer adds a chapter to own novel / to another writer's novel | 201 / 403 `NOT_OWNER` |
| TC-003-07 | A | Owner switches back to READER | Their novels stay public; writer-only endpoints return 403 `WRITER_ROLE_REQUIRED` |
| TC-003-08 | E | Profile page as signed-in user (req_031); site header | Role switch on the Profile page works without reload; no role switch in the header; guests cannot open the page |

## req_004 — Chapter upload Mode 1: manual editor + preview

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-004-01 | A | `POST /chapters/preview/` | 200 with sanitized HTML; no chapter created |
| TC-004-02 | U | Sanitize content with `<script>`, `onerror=`, `<iframe>`, external `<img src>` | All removed; allowed tags (`p`, `br`, `strong`, `em`, `u`, `h2`, `h3`, `blockquote`, `hr`, own `img`) kept |
| TC-004-03 | A | `POST /novels/{id}/chapters/` with `schedule.mode = NOW` | 201, `PUBLISHED`, `published_at` set, `position` = last + 1 |
| TC-004-04 | A | Create chapter without `title` or `content_html` | 400 `VALIDATION_ERROR` |
| TC-004-05 | E | Write → Upload → preview → Confirm | Nothing visible to a guest before Confirm; visible after |
| TC-004-06 | E | Same content shown in preview and on the Chapter reader page | Rendered HTML identical (snapshot) |
| TC-004-07 | E | Insert an image at a chosen spot in the editor (Phase 2) | Image appears at that position in preview and reader page |
| TC-004-08 | U | Type a title and content, leave the page, come back (same tab); then Discard; Confirm; sign out | Draft restored with a "Restored your unsaved draft" notice; Discard brings back the empty / saved chapter; after Confirm or sign-out nothing is restored |
| TC-004-09 | U | `beforeunload` with no changes / after typing | Not prevented / prevented (browser asks "Leave site?") |
| TC-004-10 | E | Preview of a long chapter at 360 and 1440 px | Confirm and Back to editing visible without scrolling |

## req_005 — Chapter upload Mode 2: multi-file upload + preview & Skip

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-005-01 | A | Upload 3 files (`.txt`, `.docx`) | 201 batch `PREVIEW` with 3 DRAFT chapters; title = file name without extension; content = file text |
| TC-005-02 | A | Upload includes a `.pdf` | 415 `UNSUPPORTED_FILE_TYPE`, `details.files` lists it; nothing created |
| TC-005-03 | A | Upload a legacy `.doc` | 415 |
| TC-005-04 | U | Convert `.docx` with several paragraphs; `.txt` UTF-8 with Thai text | One `<p>` per paragraph; Thai text unchanged |
| TC-005-05 | A | New batch | Chapters in upload order |
| TC-005-06 | A | `PATCH sort_mode = ALPHABETICAL` with files `Ch 10`, `Ch 2`, `Ch 1` | Order `Ch 1`, `Ch 2`, `Ch 10` |
| TC-005-07 | A | `PATCH sort_mode = MANUAL` with valid ids / ids not in the batch | New order / 400 |
| TC-005-08 | A | `PATCH sort_mode = UPLOAD_ORDER` after reordering | Original upload order restored |
| TC-005-09 | A | Edit a chapter in the preview, then confirm | Published title and content = edited values |
| TC-005-10 | A | Confirm with no chapter `reviewed` (Skip) | All chapters published in the shown order |
| TC-005-11 | A | Guest opens a chapter of a batch still in `PREVIEW` | 404 |
| TC-005-12 | A | `DELETE` batch in `PREVIEW` / after `CONFIRMED` | 204 and drafts removed / 400 |
| TC-005-13 | A | Another writer reads or edits the batch | 403 `NOT_OWNER` |
| TC-005-14 | A | A file > 2 MB / more than 50 files / no files | 413 `FILE_TOO_LARGE` (`details.files`) / 400 / 400; nothing created |
| TC-005-15 | A | `.txt` that is not UTF-8, or a broken `.docx` | 415 `UNSUPPORTED_FILE_TYPE`, `details.files` lists it; nothing created |
| TC-005-16 | A | `PATCH` / confirm a batch that is no longer in `PREVIEW` | 400 `VALIDATION_ERROR` |
| TC-005-17 | E | Writer uploads 10 `.docx` files, reorders them, edits one in the preview, presses Skip | All 10 chapters published with the right titles, order and the edited content (Phase 2 "done when") |
| TC-005-18 | E | Review a long chapter at 360 and 1440 px | Looks good, Edit, Back to list and Skip visible without scrolling; Edit opens the editor |
| TC-005-19 | U | Upload, leave the page, come back (same tab); batch no longer `PREVIEW` or 404; after Publish all / Cancel upload | Same batch shown again with a notice; stale batch → start page and forgotten; nothing restored after publish / cancel |
| TC-005-20 | U | Unsaved chapter edit in the batch, leave and come back | The edit form opens again with the unsaved title and content |
| TC-005-21 | U | `beforeunload` with nothing chosen / files chosen / batch open | Not prevented / prevented / prevented |
| TC-005-22 | E | Upload files, follow a link away, open the upload page again | The same batch is listed; publishing it works |

## req_006 — Chapter reader page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-006-01 | A | Open first, middle, last published chapter | `previous` null / both set / `next` null |
| TC-006-02 | A | Novel has DRAFT, SCHEDULED, banned and deleted chapters between published ones | `previous` / `next` skip them |
| TC-006-03 | A | DRAFT or SCHEDULED chapter: guest / owner | 404 / 200 |
| TC-006-04 | A | Chapter of a banned or deleted novel | 404 |
| TC-006-05 | E | Click next / previous | Navigates to the right chapter |
| TC-006-06 | U | Reader page: toolbar on a middle chapter / the first chapter; site header; Home | Toolbar: Previous, Contents, Next (first chapter: Previous disabled, not a link). Header has Novel info (`/novels/{id}`) on the reader page only |
| TC-006-07 | U | Click Contents | Pop-up lists every chapter from `GET /novels/{id}/chapters/` in order, current one `aria-current="page"`; choosing one opens it and closes the pop-up; Close closes it |
| TC-006-08 | E | Long chapter at 360 and 1440 px: scroll down to the middle, then up a little | Toolbar always visible; header hidden after scrolling down, visible again (with Novel info) after scrolling up |
| TC-006-09 | E | Open Contents, choose another chapter; open again and press Esc | That chapter opens; Esc closes the pop-up |
| TC-006-10 | U | `useHideOnScroll`: scroll down past the header, scroll up, back near the top, inactive | Hidden / shown / shown / never hidden |

## req_007 — Novel info page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-007-01 | A | `GET /novels/{id}/` | Contains `cover_url`, `title`, `tags`, `type`, `related_links`, `illustrator`, `author_name`, `status`, `synopsis`, `chapter_count` |
| TC-007-02 | A | `GET /novels/{id}/chapters/` as guest | Only PUBLISHED chapters, ordered by `position` |
| TC-007-03 | A | `type = ORIGINAL` | `original_title`, `original_language`, `translator` are null |
| TC-007-04 | A | Create `ORIGINAL` novel with `original_title` | 400 `VALIDATION_ERROR` |
| TC-007-05 | A | Create `TRANSLATED` novel without `translator` | `translator` = writer's `display_name` |
| TC-007-06 | E | Novel form / page with type ORIGINAL vs TRANSLATED | Translated fields shown only for TRANSLATED |
| TC-007-07 | A | `GET /novels/{id}/chapters/` after the viewer opened chapter 1 (signed in; guest with the same `anon_id`); another user; guest without `anon_id` | `is_read` true only for chapter 1 of that viewer; false for everyone else; no `anon_id` cookie is set by the list |
| TC-007-08 | U | Novel page chapter list and reader Contents pop-up with `is_read` true / false | Read chapters show "✓ Read" (and a dimmed title); unread ones do not; in Contents the current chapter has no mark (it is already highlighted) |
| TC-007-09 | E | Reader opens chapter 1, goes back to the novel page | Chapter 1 shows "✓ Read", chapter 2 does not |

## req_008 — Home page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-008-01 | A | `GET /home/` | `recently_updated` ordered by `last_published_at` desc, max 20 |
| TC-008-02 | A | Guest / user with likes | `liked_recently_updated` null / only liked novels, newest update first |
| TC-008-03 | U | 12 novels with different 30-day likes and reads | `most_liked` = top 5 by likes; `most_read` = top 5 by reads excluding those 5 |
| TC-008-04 | U | A novel is #1 in both likes and reads | Appears only in `most_liked`; `most_read` takes the next novel |
| TC-008-05 | U | Likes / reads older than 30 days | Not counted in the window |
| TC-008-06 | U | Only 3 novels have activity in the last 30 days | Group filled to 5 from all-time totals |
| TC-008-07 | U | Two novels with equal score | More recent `last_published_at` ranks higher |
| TC-008-08 | U | Banned / deleted novels; 18+ novel for user without age confirmation | Excluded |
| TC-008-09 | U | New likes after `recompute()` | `/home/` unchanged until the next `recompute()` |
| TC-008-10 | A | Open the same chapter 5 times within 24 h (same user / same `anon_id`) | 1 read recorded; a 6th open after 24 h → 2 reads |
| TC-008-11 | A | Guest without an `anon_id` cookie opens a chapter | Response sets `anon_id` (HttpOnly, SameSite=Lax); a forged / malformed `anon_id` is replaced, not stored |
| TC-008-12 | A | Reads recorded | `Novel.total_reads` +1 per recorded read; owner opening an unpublished chapter records nothing |
| TC-008-13 | U | Open Home as guest / as writer | Hero: logo, heading "SpiralNovel", "Start reading" jumps to Recommended (or Recently updated when empty); writers also get "Create novel"; the header's site name "SpiralNovel" links to Home |

## req_009 — Writer: edit & delete own novels and chapters

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-009-01 | A | Owner `PATCH /novels/{id}/` | 200, fields updated |
| TC-009-02 | A | `PATCH` with `related_links` | Whole list replaced |
| TC-009-03 | A | Non-owner `PATCH` / `DELETE` novel | 403 `NOT_OWNER` |
| TC-009-04 | A | Owner `DELETE /novels/{id}/` | 204; novel, its chapter list and all its chapters → 404 for others; DB rows kept (`state = DELETED`) |
| TC-009-05 | A | Owner / non-owner `PATCH` and `DELETE` a chapter | 200, 204 / 403 |

## req_010 — Images inside chapters

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-010-01 | A | Writer `POST /images/` with JPG, PNG, WebP ≤ 5 MB | 201 with `url`, `width`, `height`, `size_bytes` |
| TC-010-02 | A | Image > 5 MB | 413 `FILE_TOO_LARGE` |
| TC-010-03 | A | GIF, or a text file renamed `.jpg` | 415 `UNSUPPORTED_FILE_TYPE` (content checked, not just extension) |
| TC-010-04 | A | Reader / guest `POST /images/` | 403 / 401 |
| TC-010-05 | E | Chapter with a 3000 px wide image at 360, 768, 1440 px viewport | No horizontal scroll (`scrollWidth <= innerWidth`) |
| TC-010-06 | A | JPG with EXIF (GPS) data | Stored file is WebP without the EXIF data |

## req_011 — Novel cover image

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-011-01 | A | Owner `PUT /novels/{id}/cover/` valid image | 200 `cover_url`; stored image is 2:3 |
| TC-011-02 | A | Cover > 2 MB / wrong type | 413 / 415 |
| TC-011-03 | A | Novel without a cover | `cover_url` = placeholder in `NovelCard` and `NovelDetail` |
| TC-011-04 | A | `DELETE /novels/{id}/cover/` | `cover_url` = placeholder |
| TC-011-05 | A | Non-owner uploads cover | 403 `NOT_OWNER` |
| TC-011-06 | E | Cover shown on Home, Search, Writer info, Liked list, Novel info | Same cover (or placeholder) everywhere (Phase 2: Home + Novel info; the other pages add it when they are built) |
| TC-011-07 | A | Upload a new cover over an old one | New `cover_url` (new file name, so browsers do not show the cached old cover) |

## req_012 — Reader: like novels & comment on chapters

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-012-01 | A | Guest `PUT /novels/{id}/like/` / `POST` comment | 401 `NOT_AUTHENTICATED` |
| TC-012-02 | A | User likes; likes again | `is_liked = true`, `total_likes` +1 once only |
| TC-012-03 | A | User unlikes; unlikes again | `is_liked = false`, `total_likes` −1 once only |
| TC-012-04 | A | User `POST /chapters/{id}/comments/` | 201 `Comment` |
| TC-012-05 | A | Comment body empty / > 2000 characters | 400 |
| TC-012-06 | A | `GET /chapters/{id}/comments/` | Paginated, oldest first |
| TC-012-07 | A | User with a per-novel ban likes / comments on that novel | 403 `NOVEL_BANNED_FOR_USER` |
| TC-012-08 | E | Guest on `/novels/12` clicks Like → (mock) Google sign-in | Lands back on `/novels/12`, signed in |
| TC-012-09 | A | Like a banned / deleted novel; comment on / list comments of an unpublished, banned or deleted chapter | 404 |
| TC-012-10 | A | `NovelDetail.is_liked` | `null` for guests; `true` / `false` for the signed-in user |
| TC-012-11 | U | Like button and comment section | Guest sees “Sign in to like / comment” links with `next` = current page; signed-in user toggles the like and posts a comment; comment body shown as plain text (HTML not rendered) |
| TC-012-12 | E | Reader likes a novel, comments on a chapter, deletes the comment | Like count +1; comment shown, then “Comment deleted” |

## req_013 — Admin: moderation, per-novel & site-wide bans

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-013-01 | A | Admin bans a novel | `state = BANNED`; 404 for others; absent from Home, search, lists |
| TC-013-02 | A | Admin unbans the novel | Visible again everywhere |
| TC-013-03 | A | Admin deletes a novel / chapter | Hidden (`state = DELETED`) |
| TC-013-04 | A | Admin bans one chapter | That chapter 404; other chapters OK; prev/next skip it |
| TC-013-05 | A | Per-novel ban: user reads, likes, comments, adds chapter to that novel | 403 `NOVEL_BANNED_FOR_USER` for all; other novels unaffected |
| TC-013-06 | A | Site-wide ban | User's session ends; `/me/` → 403 `ACCOUNT_BANNED`; email added to `BlockedEmail` |
| TC-013-07 | A | Site-banned user signs in again via Google (mock) | Redirect to `/banned?until=...`; not signed in |
| TC-013-08 | A | New Google sign-up with a blocklisted email | Redirect to `/banned?reason=email_blocked`; no user created |
| TC-013-09 | A | Site-banned user's novels, chapters, comments | Hidden; restored after lift |
| TC-013-10 | A | Ban with `duration_days = 7` / `null` | `expires_at` = +7 days / null (permanent) |
| TC-013-11 | U | `expire_bans()` after `expires_at` | Ban lifted, email removed from blocklist; permanent bans untouched |
| TC-013-12 | A | Admin lifts a ban early | `is_active = false`; email unblocked; user can sign in |
| TC-013-13 | A | `scope = NOVEL` without `novel_id` | 400 |
| TC-013-14 | A | Ban error responses | `details.expires_at` present (null for permanent) |
| TC-013-15 | A | Non-admin calls every `/admin/...` endpoint (parametrized) | 403 `ADMIN_REQUIRED` |
| TC-013-16 | A | A timed ban passes `expires_at` and `expire_bans()` has **not** run yet | Ban already inactive: user can sign in / read; email no longer blocked (correctness never waits for the job runner) |
| TC-013-17 | A | Admin bans another admin or themselves; ban an unknown user / novel | 400 `VALIDATION_ERROR` |
| TC-013-18 | A | Per-novel ban: novel page, chapter list, comments list, cover upload, Mode 2 batch | 403 `NOVEL_BANNED_FOR_USER` with `details.expires_at` |
| TC-013-19 | U | Frontend gets 403 `ACCOUNT_BANNED` from `/me/`; `/banned?until=…` / `?until=permanent` / `?reason=email_blocked` | Sent to `/banned`; page shows the end date in UTC+7, “permanently”, or the blocked-email message |
| TC-013-20 | U | Novel / chapter page answers 403 `NOVEL_BANNED_FOR_USER` | Message with the ban end date (or “permanently”) instead of the content |
| TC-013-21 | E | Admin (API) bans a reader from a novel, then site-wide | Reader sees the novel-ban message on the chapter; after the site ban the next page load goes to `/banned` with the end date |
| TC-013-22 | U | `manage.py set_admin --email <x>` for an existing user; `--remove`; unknown email | `is_admin` set / cleared and logged (user id only); unknown email → error, no user created |

### Background jobs (`api/jobs.py`, from Phase 3)

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-JOB-01 | U | `run_due_jobs()` twice within a job's `every` interval, then after it | Job runs once, then again after the interval |
| TC-JOB-02 | U | The job's lock is already held (another runner is running it) | Job is skipped, no error |
| TC-JOB-03 | U | One job raises an exception | Error logged; the other jobs still run; the failed job is retried on the next run |
| TC-JOB-04 | U | `enqueue(name, **kwargs)` inside a transaction | Job runs only after commit, with the kwargs; unknown name → error |
| TC-JOB-05 | U | `manage.py run_jobs` (one pass) | Runs the due jobs (`expire_bans` is registered) |

## req_014 — Extensibility: API-first, versioned API, modular apps

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-014-01 | U | Walk all URL patterns | Every API route starts with `/api/v1/` (except Django admin; the Google callback is under `/api/v1/auth/`) |
| TC-014-02 | A | Trigger 400, 401, 403, 404, 409 responses (parametrized) | Body shape `{"error": {"code", "message", "details"}}` |
| TC-014-03 | A | Any list endpoint | Shape `{"count", "next", "previous", "results"}`; `page_size` capped at 50 |
| TC-014-04 | U | `INSTALLED_APPS` | Contains `accounts`, `novels`, `chapters`, `social`, `moderation`, `stats` |
| TC-014-05 | CI | Frontend source | No hardcoded `http://localhost:8000` (CI step) |

## req_015 — Search page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-015-01 | U | Tokenize `"Dark  Magic"` | `["dark", "magic"]` |
| TC-015-02 | U | Tokenize `"ระบบเวทมนตร์"` | `["ระบบ", "เวทมนตร์"]` |
| TC-015-03 | U | Create / rename a novel | `title_tokens` updated |
| TC-015-04 | A | `q=dark magic academy` with titles "Dark Night", "Academy of Dark Arts and Magic", "Dark Magic Academy" | Order: Dark Magic Academy → Academy of Dark Arts and Magic → Dark Night |
| TC-015-05 | A | `q=DARK` vs `q=dark` | Same results |
| TC-015-06 | A | `q` + `tags` together | Only novels matching both |
| TC-015-07 | A | Banned / deleted novels; query with no match | Excluded; 200 with empty `results` |
| TC-015-08 | A | Thai query `ระบบเวทมนตร์` vs title "ระบบเวทมนตร์ไร้ขีดจำกัด" | Match found |
| TC-015-09 | A | `q` with only spaces / punctuation; `sort=relevance` without `q`; `q` longer than 200 characters; `q` with `sort=likes` | No search (normal list); 400 `VALIDATION_ERROR`; 400 `VALIDATION_ERROR`; matches ordered by likes |
| TC-015-10 | U | Tokenize `"Re:Zero — เกิดใหม่!"` | Punctuation dropped: `["re", "zero", …Thai words]`, no empty or punctuation-only words |
| TC-015-11 | U | `/search?q=magic&tags=romance` page; search box in the header | Query and tags come from the URL and are sent to `GET /novels/`; submitting the header box opens `/search?q=…`; on mobile the header shows a search icon linking to `/search` |
| TC-015-12 | E | Writer creates a novel with a Thai title (no spaces) and a tag; reader searches part of the title with that tag | Novel listed first |

## req_016 — Writer info page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-016-01 | A | `GET /writers/{id}/` | `writer`, `novel_count` (visible novels only), `total_likes`, `joined_at` |
| TC-016-02 | A | `GET /novels/?writer={id}` | Only that writer's visible novels |
| TC-016-03 | A | Unknown id / site-banned writer | 404 |
| TC-016-04 | U | `/writers/:id` page; writer name on the novel page | Avatar, display name, "N novels · N likes · Member since", the writer's novels from `GET /novels/?writer=` with `?page=` in the URL; unknown writer → "Not found"; the novel page's Writer field links to `/writers/:id` |

## req_017 — Additional pages

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-017-01 | E | Sign-in page | Only "Continue with Google"; no password field |
| TC-017-02 | A | Writer `GET /me/novels/`; reader calls it | Own novels with `draft_count`, `scheduled_count` / 403 |
| TC-017-08 | E | Writer dashboard | Lists the writer's novels with links to create a novel and upload chapters (Mode 1 / Mode 2) |
| TC-017-03 | A | `GET /me/chapters/?status=SCHEDULED` | Only the writer's own scheduled chapters |
| TC-017-04 | A | Admin `GET /admin/users/?q=&role=&banned=` | Users with `email`; filters work |
| TC-017-05 | E | Admin dashboard: click copy next to an email | Email is in the clipboard |
| TC-017-06 | E | Profile page (req_031) in Phase 5 | Theme selector present (email read-only: TC-031-02) |
| TC-017-07 | E | Non-admin opens the admin dashboard route | Redirected / "not allowed" page |
| TC-017-09 | U | Admin dashboard: search users with filters, ban a user (site / one novel, days / permanent), lift a ban, add / delete a tag | The right API calls are made; lists refresh; duplicate tag name error shown |
| TC-017-10 | U | Admin opens a novel / chapter page | "Admin actions" with Ban and Delete (confirm; admin delete says the writer cannot restore); hidden for non-admins |

## req_018 — Edit & delete comments

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-018-01 | A | Author `PATCH /comments/{id}/` | 200, body updated, `is_edited = true` |
| TC-018-02 | A | Another user `PATCH` / `DELETE` | 403 `NOT_OWNER` |
| TC-018-03 | A | Author `DELETE` | 204; list shows `is_deleted = true`, `body = null`; DB row kept |
| TC-018-04 | A | Admin `DELETE` any comment | 204 |
| TC-018-05 | A | Admin `PATCH` someone else's comment | 403 |
| TC-018-06 | A | Author `PATCH` with empty / spaces-only / 2001-char body; the same text; a deleted comment; chapter banned; author banned from the novel | 400 `VALIDATION_ERROR` ×3; 200 with `is_edited` unchanged; 404; 404; 403 `NOVEL_BANNED_FOR_USER` |
| TC-018-07 | U | Comment section: Edit on the user's own comment (not on others') → change text → Save; Cancel; invalid text | Text replaced in place with "(edited)" after the date; Cancel restores the comment; API error shown under the field |
| TC-018-08 | E | User posts a comment, edits it, reloads the chapter | New text with "(edited)" |

## req_019 — Admin: back-office statistics

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-019-01 | A | `POST /stats/visit/` twice on the same day (same `anon_id`), once the next day | 2 `SiteVisit` rows |
| TC-019-02 | A | `GET /admin/stats/traffic/?period=day|week|month` | Correct buckets with `visits` and `unique_visitors` |
| TC-019-03 | A | Visit at `2026-12-01T23:30:00Z` | Counted on 2 Dec (UTC+7 day boundary) |
| TC-019-04 | A | `GET /admin/stats/users/` | `total`, `readers`, `writers` (by current `active_role`), `admins`, `site_banned` correct |
| TC-019-05 | A | Non-admin calls stats | 403 `ADMIN_REQUIRED` |

## req_020 — Novel tags & tag filter

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-020-01 | A | `GET /tags/` on a fresh database | `romance`, `comedy`, `glue`, `drama` (data migration) |
| TC-020-02 | A | Admin `POST /admin/tags/` new / duplicate name; non-admin | 201 / 400 / 403 |
| TC-020-03 | A | Admin `DELETE /admin/tags/{id}/` | Tag removed from all novels |
| TC-020-04 | A | Tags chosen at novel creation, then owner `PUT /tags/` immediately | 200 (creation does not start cooldown) |
| TC-020-05 | A | Owner changes tags, then again within 7 days | 409 `TAG_COOLDOWN` with `next_tag_change_at` |
| TC-020-06 | A | Owner changes tags again after 7 days | 200 |
| TC-020-07 | A | Changing tags on novel A, then novel B | B allowed (cooldown is per novel) |
| TC-020-08 | A | Non-owner `PUT /tags/`; unknown tag id | 403 / 400 |
| TC-020-09 | A | `GET /novels/?tags=romance,drama` | Only novels having **both** tags |
| TC-020-10 | A | Owner `PUT /tags/` with the same tags it already has, during the cooldown | 200; `tags_changed_at` unchanged (not a change) |
| TC-020-11 | A | `GET /novels/` with `writer`, `type`, `status`, combined with `tags` | Only novels matching every filter; paginated `NovelCard` |
| TC-020-12 | A | `GET /novels/?sort=recent|likes|reads` | Newest chapter first (novels with no chapter last) / most likes / most reads |
| TC-020-13 | A | `GET /novels/` with a deleted, banned or site-banned writer's novel; unknown tag slug | Hidden novels never listed; unknown slug → empty list |
| TC-020-14 | A | `GET /novels/?type=X`, `?sort=X`, `?writer=abc`, more than 10 tags | 400 `VALIDATION_ERROR` |
| TC-020-15 | U | Novel form: pick tags when creating; edit page saves tags on their own; during the cooldown | Create sends `tag_ids`; edit calls `PUT /tags/`; during the cooldown the tags cannot be changed and the date they can is shown |
| TC-020-16 | U | `/novels?tags=romance` page; tag on a novel page | Filters come from the URL and are sent to `GET /novels/`; changing one updates the URL; a tag links to `/novels?tags=<slug>` |
| TC-020-17 | E | Writer sets tags on a novel; reader filters by that tag; writer tries again | Novel listed under the tag; second change blocked with the date shown |
| TC-020-18 | E | Click a novel card's cover / author text; its tag chip; a dashboard button on it | Cover and text open `/novels/:id`; the tag opens `/novels?tags=<slug>`; the button opens its own page |

## req_021 — Liked novels list

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-021-01 | A | `GET /me/likes/` | Only liked novels, most recently updated first |
| TC-021-02 | A | Unlike a novel / novel gets banned | Disappears from the list |
| TC-021-03 | A | Guest | 401 |
| TC-021-04 | U | `/likes` page; Profile page | Liked novels as `NovelCard`s (or "You have not liked any novels yet"); guest sees a sign-in link with `next=/likes`; Profile links to `/likes` and to the user's own writer page |
| TC-021-05 | E | Reader likes a novel, opens Liked novels from the Profile page, then the novel's Writer link | Only the liked novel is listed; the writer page shows the writer's name, "2 novels · 1 like" and both novels |

## req_022 — Scheduled chapter publishing

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-022-01 | A | Create chapter with `SCHEDULE` inside now → +3 days | 201, `SCHEDULED`, `publish_at` set; guest → 404 |
| TC-022-02 | A | Time in the past, beyond +3 days, or `day_offset = 4` | 400 `SCHEDULE_OUT_OF_RANGE` |
| TC-022-03 | U | `publish_due_chapters()` before / at / after `publish_at` | Unchanged / PUBLISHED with `published_at` / PUBLISHED; novel `last_published_at` updated |
| TC-022-04 | A | Batch confirm `NOW` | All chapters published immediately |
| TC-022-05 | A | Batch confirm `SAME_TIME` | All chapters share one `publish_at` |
| TC-022-06 | U | `FIXED_INTERVAL` base day 0 17:30, interval 1 DAY, 3 chapters | 17:30 on day 0, 1, 2 (UTC+7) |
| TC-022-07 | U | `FIXED_INTERVAL` base 20:00, interval 90 MINUTE | 20:00, 21:30, 23:00 |
| TC-022-08 | A | `FIXED_INTERVAL` with 8 chapters | 400 `BATCH_TOO_LARGE` |
| TC-022-09 | A | Interval 0; 3 DAY; 49 HOUR; 2881 MINUTE | 400 |
| TC-022-10 | A | Interval 2 DAY; 48 HOUR; 2880 MINUTE | Accepted |
| TC-022-11 | A | Interval sent with two units | 400 |
| TC-022-12 | A | Base on day +3, interval 1 DAY, 7 chapters | Accepted (limit applies to base only) |
| TC-022-13 | A | `PATCH` schedule on a SCHEDULED chapter / on a PUBLISHED chapter | 200 rescheduled / 400 |
| TC-022-14 | E | Schedule form and Writer dashboard | Times entered and shown in UTC+7 |

## req_023 — Chapter drafts

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-023-01 | A | Create chapter with `DRAFT` | 201, `DRAFT`; guest 404; not in public chapter list; owner sees it with `include=all` |
| TC-023-02 | A | `PATCH` draft with `schedule.mode = NOW` | PUBLISHED |
| TC-023-03 | A | Another user opens the draft | 404 |
| TC-023-04 | A | Draft exists | Does not change `last_published_at` or prev/next of published chapters |

## req_024 — Report content

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-024-01 | A | User reports a NOVEL, CHAPTER, COMMENT | 201, `status = OPEN` |
| TC-024-02 | A | Guest reports | 401 |
| TC-024-03 | A | Unknown `target_id` or invalid `target_type` | 400 |
| TC-024-04 | A | Admin `GET /admin/reports/?status=OPEN&target_type=COMMENT` | Filtered list with `target_preview` |
| TC-024-05 | A | Admin resolves as RESOLVED / DISMISSED; non-admin tries | `resolved_at` set / 403 |
| TC-024-06 | A | Same user reports the same item again while their report is OPEN; again after it is resolved | 409 `REPORT_ALREADY_OPEN`; 201 |
| TC-024-07 | A | `reason` empty / spaces only / 501 characters | 400 `VALIDATION_ERROR` |
| TC-024-08 | A | 11th report by one user within an hour (LocMemCache) | 429 `THROTTLED`; another user can still report |
| TC-024-09 | A | Target the reporter cannot see: deleted / banned novel, unpublished / banned chapter, deleted comment, content of a site-banned writer | 400 `VALIDATION_ERROR` (same as an unknown id) |
| TC-024-10 | A | Resolve a report that is not OPEN | 409 `REPORT_NOT_OPEN`; `resolved_at` unchanged |
| TC-024-11 | A | Report list after the target was banned / deleted | Report still listed with `target_preview`, `target_state` = `BANNED` / `DELETED` and `target_link` |
| TC-024-12 | A | `GET /admin/banned-content/?type=NOVEL` / `CHAPTER` after banning; after unbanning | Banned item listed (with novel and writer); gone after unban; deleted items never listed |
| TC-024-13 | U | Report button on novel / chapter / comment: send a reason; 409; guest or the content's owner | Dialog closes with "Report sent"; "You already reported this" shown; no Report button |
| TC-024-14 | U | Admin Reports tab: filter, Resolve / Dismiss, Unban from a row | Request sent with the filter; row shows the new status; Unban calls the unban endpoint and the row shows `ACTIVE` |
| TC-024-15 | U | Admin Banned tab: Novels / Chapters, Unban | Lists banned items; Unban removes the row |
| TC-024-16 | E | Reader reports a chapter → admin sees it in Reports, bans the chapter, unbans it in the Banned tab, resolves the report | Each step shown in the UI; chapter readable again |

## req_025 — Content rating (18+)

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-025-01 | A | User without age confirmation opens an `ADULT_18` chapter | 403 `AGE_CONFIRMATION_REQUIRED` |
| TC-025-02 | A | `POST /me/age-confirmation/`, then open again | 200 |
| TC-025-03 | A | Guest without / with header `X-Age-Confirmed: 1` | 403 / 200 |
| TC-025-04 | A | `GENERAL` chapter | Never needs confirmation |
| TC-025-05 | E | 18+ novel card and first chapter open | "18+" label; one-click confirm dialog |

## req_026 — Dark / Light theme

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-026-01 | E | First visit with system dark mode | Dark theme |
| TC-026-02 | E | Guest picks Light, reloads | Still Light (saved in browser) |
| TC-026-03 | A | `PATCH /me/ {"theme":"DARK"}`; invalid value | Saved / 400 |
| TC-026-04 | E | Signed-in user picks Dark, signs in on a new browser | Dark applied |
| TC-026-05 | E | Reload with Dark saved | No light flash before first paint |

## req_027 — Discourage copying on the chapter reader page

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-027-01 | E | Reader page: select all + Ctrl/Cmd+C | Chapter text not copied to the clipboard |
| TC-027-02 | E | Reader page: right-click, drag text | Context menu and drag blocked |
| TC-027-03 | E | Novel info page and comments | Text still selectable and copyable |
| TC-027-04 | M | Copy via dev tools | Still possible — expected limitation, not a bug |

---

## req_028 — Security baseline (OWASP Top 10:2025)

| TC | Level | OWASP | Scenario | Expected |
|---|---|---|---|---|
| TC-028-01 | A | A01 | Every write endpoint as guest / wrong role / non-owner (matrix); the matrix lists every write route found in the URL config | 401 / 403 `WRITER_ROLE_REQUIRED` / 403 `NOT_OWNER`; a write route missing from the matrix fails the test |
| TC-028-02 | A | A01 | Send server-owned fields (`writer`, `state`, `total_likes`, `is_admin`, `email`, `active_role` on `PATCH /me/`; chapter `novel`, `position`, `status`, `published_at`, `state`) | Ignored; values unchanged |
| TC-028-03 | A | A01 | Related link with `javascript:`, `data:`, `file:` or `ftp:` URL | 400 `VALIDATION_ERROR` |
| TC-028-04 | A | A02 | Any API response | Has `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin` |
| TC-028-05 | A | A02 | Unknown URL under `/api/`; request with `Accept: text/html` | JSON 404 `NOT_FOUND`; JSON response, never an HTML page |
| TC-028-06 | U | A02 | Start with `DJANGO_DEBUG=0` and no `DJANGO_SECRET_KEY` | Startup fails (`ImproperlyConfigured`) |
| TC-028-07 | A | A04 | Public novel detail; Home, chapter list, chapter, comments with other users' data | `writer` has only `id`, `display_name`, `avatar_url`; no response contains anyone's email |
| TC-028-08 | A | A05 | SQL injection payloads in path, query params and JSON body (novels, chapters, profile) | No 500; payload stored / returned as plain text; ids in the path → 404; tables intact |
| TC-028-09 | U | A05 | Scan app code (not migrations / tests) | No `.raw(`, `.extra(`, `cursor(`, `RawSQL(` |
| TC-028-10 | A | A06 | Guest over the per-minute limit; another IP; health check | 429 `THROTTLED` with `details.retry_after` and `Retry-After` header; other IP not affected; `/health/` never limited |
| TC-028-11 | A | A06 | `synopsis` > 5000 chars; > 10 related links; chapter `title` > 300 or `content_html` > 200 000 chars | 400 `VALIDATION_ERROR` |
| TC-028-12 | A | A07 | Sign in with Google; reuse old session after logout; deactivate a signed-in user | Session key changes on sign-in; old session → 401; deactivated user → 401 |
| TC-028-13 | A | A07 | Cookies from `/auth/csrf/` and sign-in | `sessionid`: `HttpOnly`, `SameSite=Lax`; `csrftoken`: `SameSite=Lax`, readable by JS |
| TC-028-14 | A | A09 | 401 / 403 / 429, sign-in, sign-out, role switch, novel delete, chapter delete | `security` log entry with event, user id, IP, method, path; no email in the log |
| TC-028-15 | A | A10 | A view raises an unexpected exception | 500 `INTERNAL_ERROR` in the error shape; no stack trace or internal message in the body |
| TC-028-16 | CI | A03 | `pip-audit -r backend/requirements.txt` (backend job), `npm audit` (frontend and e2e jobs) | No known vulnerabilities; otherwise the job fails |
| TC-028-17 | A | A07 | 5 wrong passwords on `/admin/login/` from one IP, then the right password; another IP | 6th attempt → 429 even with the right password; other IP can still sign in; lockout logged |
| TC-028-18 | E | A02 | Load the SPA through nginx (home, client-side routes, chapter reader, editor preview) | `Content-Security-Policy` (with `frame-ancestors 'none'`), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` present; page renders with no CSP violations; `Server` header has no nginx version |
| TC-028-19 | U | A06 | Settings with `REDIS_URL` set / not set | Default cache is Redis / local memory |
| TC-028-20 | A | A06 | One user posts comments / toggles likes over the limit; another user; reading comments | 429 `THROTTLED` with `retry_after`; other users and GET requests are not affected |
| TC-028-21 | A | A06 | One user sends `PATCH /me/` 11 times within an hour (LocMemCache); `GET /me/`; another user | 11th → 429 `THROTTLED`; GET and other users not affected |
| TC-028-22 | U | A06 | Settings with `DJANGO_THROTTLE_ANON` unset / `1000/min` / `abc` | Guest rate 120/min / 1000/min / the app refuses to start (`ImproperlyConfigured`) |

Related checks already covered elsewhere: open redirect (TC-002-05), OAuth `state` (callback tests in req_002), CSRF (TC-G-04), password URLs absent (TC-002-09).

## req_029 — Writer: restore a deleted novel or chapter within 3 days

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-029-01 | A | Owner deletes a novel; `GET /me/novels/?deleted=true` | Listed with `deleted_at` and `restore_until` = `deleted_at` + 72 h; not in the normal list |
| TC-029-02 | A | Owner restores within 72 h | 200 `NovelDetail`; novel, its chapters, likes and reads are visible again |
| TC-029-03 | A | Restore 72 h + 1 s after deletion (fixed `now`) | 409 `RESTORE_EXPIRED` with `details.restore_until`; still deleted; no longer listed |
| TC-029-04 | A | Novel / chapter deleted by an admin | Not listed; owner restore → 404 |
| TC-029-05 | A | Restore: guest / reader / another writer | 401 / 403 `WRITER_ROLE_REQUIRED` / 403 `NOT_OWNER` (access matrix) |
| TC-029-06 | A | Owner deletes a chapter; `GET /novels/{id}/chapters/?include=deleted`; restores it | Listed with `restore_until`; after restore readable again and back in prev / next |
| TC-029-07 | A | Chapter restore after 72 h; chapter of a deleted novel; chapter that is not deleted | 409 `RESTORE_EXPIRED` / 404 / 404 |
| TC-029-08 | A | Chapter deleted on its own, then the novel deleted and restored | The chapter stays deleted (still restorable in its own window) |
| TC-029-09 | U | Dashboard “Recently deleted” and novel page “Deleted chapters” | Shown with the restore deadline in UTC+7; Restore calls the API and moves the item back; delete confirmations mention the 3 days |
| TC-029-10 | E | Writer deletes a chapter and the novel, restores the novel from the dashboard, then the chapter from the novel page | Both readable by a guest again |

## req_030 — Responsive layout: mobile to desktop

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-030-01 | E | Every page (`/`, `/signin`, `/banned`, `/novels`, `/search`, `/dashboard`, `/profile`, `/likes`, `/writers/:id`, `/novels/new`, `/novels/:id`, `/novels/:id/edit`, `/novels/:id/chapters/new`, `/novels/:id/chapters/upload`, `/chapters/:id`, `/chapters/:id/edit`, `/admin` and each of its tabs) at 360, 768 and 1440 px, with a long unbroken novel title, synopsis, chapter text, comment and display name (Thai + Latin, no spaces) | No horizontal scroll (`scrollWidth <= innerWidth`) |
| TC-030-02 | E | Signed-in writer opens Home at 360 px | Every header link and button is fully inside the screen |
| TC-030-03 | E | Reader opens the Report dialog on a chapter at 360 px | Dialog and its buttons fully inside the screen; no horizontal scroll |

## req_031 — Profile page: display name, role switch, account info

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-031-01 | U | Site header as signed-in user (with / without Google picture) and as guest | Avatar (or first letter of the display name) at the top right links to `/profile`; guest sees "Sign in"; no role switch or Sign out in the header |
| TC-031-02 | U | Open `/profile` | Avatar, display name, email read-only, "Member since" in UTC+7, role switch, Edit display name, Sign out |
| TC-031-03 | U | Guest opens `/profile` | Sign-in page with `next=/profile` |
| TC-031-04 | A | `PATCH /me/` with `display_name` `"  Ploy  "` / `""` / `"   "` / 51 chars / 50 chars | Saved as `"Ploy"` / 400 / 400 / 400 `VALIDATION_ERROR` (`details.display_name`) / saved |
| TC-031-05 | U | Save a new display name; then an invalid one | Header and page show the new name without reload; the API error is shown under the field |
| TC-031-06 | E | User comments, changes display name on the Profile page, reopens the chapter | Old comment shows the new name |
| TC-031-07 | E | Switch Reader → Writer on the Profile page | Dashboard link appears in the header without reload; switching back hides it |
| TC-031-08 | U | Open Profile from another page and press Back; open `/profile` directly and press Back | Returns to that page / goes to Home |

## req_032 — Chapter numbers and reordering chapters

| TC | Level | Scenario | Expected |
|---|---|---|---|
| TC-032-01 | A | Create chapters without `number`: first chapter; after `1, 2, 2.1` | `"1"`; `"3"` (next run number) |
| TC-032-02 | A | `number` `"1.1"`, `0`, `1.25`, `"99999.99"` / `-1`, `1.234`, `"abc"`, `100000` | Saved, returned without trailing zeros / 400 `VALIDATION_ERROR` (`details.number`) |
| TC-032-03 | A | Duplicate number in the same novel; same number in another novel; number of a deleted chapter | 409 `CHAPTER_NUMBER_TAKEN` / saved / saved |
| TC-032-04 | A | `PUT /chapters/order/` with `chapter_ids`; missing, extra or unknown id; guest / reader / other writer | List, previous / next follow the new order / 400 / 401 / 403 `WRITER_ROLE_REQUIRED` / 403 `NOT_OWNER` (access matrix) |
| TC-032-05 | A | `PUT /chapters/order/ {"by": "NUMBER"}` with numbers `1, 2, 1.1, 3` (incl. a draft) | Order `1, 1.1, 2, 3`; numbers unchanged |
| TC-032-06 | A | Reorder while a Mode 2 batch of the novel is in `PREVIEW` | 409 `BATCH_IN_PREVIEW`; order unchanged |
| TC-032-07 | A | Mode 2 upload after chapter `5`; reorder the batch; `PATCH` a batch chapter number (free / taken) | Numbers `6, 7, 8` in upload order; run again in the new order; saved / 409 |
| TC-032-08 | A | Restore a deleted chapter `5` when `5` is used / `5` and `5.1` are used / `5` is free | Number `5.1`, `renumbered_from` `"5"` / `5.2` / `5`, `renumbered_from` `null` |
| TC-032-09 | U | Data migration on a novel with chapters (some deleted) | Not-deleted chapters numbered `1, 2, 3 …` in position order; constraint holds |
| TC-032-10 | U | Mode 1 editor; Mode 2 preview; novel page reorder (owner) | Chapter number field prefilled with the next run number; numbers shown and editable; ↑ / ↓ and Sort by chapter number change the list; Save order sends `chapter_ids`; duplicate number error shown under the field |
| TC-032-11 | E | Writer adds a special chapter `1.1` after `1, 2`, sorts by chapter number and saves | Reader sees "Chapter 1.1" between 1 and 2 in the list, Contents and previous / next |
| TC-032-12 | U | Restore response with `renumbered_from` | Notice "Chapter number 5 is already used; restored as 5.1" with an Edit number button; dismissing keeps 5.1 |
