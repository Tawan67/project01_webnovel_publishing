# Roadmap — SpiralNovel (Web Novel Publishing Platform)

Based on PRD v0.9. Every req_id (001–032) is assigned to exactly one phase; a few are delivered in parts (marked "part").

| Phase | Name | Main reqs | Result |
|---|---|---|---|
| 1 | Foundation, Auth & basic CRUD | 001, 002, 003, 004, 006, 007, 009, 014, 028 | Sign in, write and read a text-only novel |
| 2 | Media & bulk upload | 005, 010, 011 | Covers, chapter images, multi-file upload |
| 3 | Engagement & moderation — **MVP launch** | 008, 012, 013, 029, 030 | All P0 done → public launch |
| 4 | Discovery & community | 015, 016, 018, 020, 021, 024, 031 | Search, tags, writer pages, liked list, reports, profile page |
| 5 | Writer tools, analytics & polish | 019, 022, 023, 025, 026, 027, 032 | Scheduling, drafts, chapter numbers & reorder, stats, 18+, theme, copy deterrent |

`017` (additional pages) is built across phases, one page at a time. `028` (security baseline) starts in Phase 1 and applies to every later endpoint. `030` (responsive layout, added 2026-12-08) was checked against every page at the end of Phase 3 and applies to every later page.

---

## Phase 1 — Foundation, Auth & basic CRUD

**Goal:** a signed-in writer can create a novel and publish a text chapter; anyone can read it.

| req_id | Scope in this phase |
|---|---|
| 014 | DRF, `/api/v1/`, split into Django apps (accounts, novels, chapters, social, moderation, stats) |
| 002 | Google OAuth 2.0 sign-in + redirect back |
| 003 | Reader ⇄ Writer role switch; writer creates novels and adds chapters |
| 004 | Mode 1 manual editor + preview + Confirm (text only, no images yet) |
| 006 | Chapter reader page + previous / next |
| 007 | Novel info page (all text fields, incl. translated-novel fields and chapter list; no cover yet) |
| 009 | Writer edits / deletes own novels and chapters |
| 001 | The above together = a working publishing site |
| 008 (part) | Home: "Recently updated" section only |
| 017 (part) | Sign-in page |
| 028 | Security baseline (OWASP Top 10:2025) for every endpoint; re-checked at the end of each phase |

**Also:** global UTC storage / UTC+7 display, HTML sanitization of chapter content, frontend routing.

**New dependencies:** `djangorestframework`, `django-allauth`, `nh3`; a router on the frontend.

**Done when:** sign in with Google → switch to Writer → create a novel → write, preview and publish a chapter → sign out → read it as a guest.

---

## Phase 2 — Media & bulk upload

**Goal:** novels look complete, and writers can upload many chapters at once.

| req_id | Scope in this phase |
|---|---|
| 011 | Cover upload (JPG/PNG/WebP, ≤ 2 MB, 2:3), default placeholder cover |
| 010 | Images in chapters (≤ 5 MB, never wider than the screen); add image placement to the Mode 1 editor |
| 005 | Mode 2: multi-file `.txt` / `.docx` upload, preview, edit, Skip, ordering (upload / alphabetical / manual). Publish **now** only — scheduling comes in Phase 5 |
| 017 (part) | Writer dashboard: my novels, create novel, upload chapters |

**New dependencies:** `Pillow`, `python-docx` (pulls in `lxml`, `typing_extensions`); a `media` volume in Docker Compose that nginx serves at `/media/`.

**Done when:** a writer uploads 10 `.docx` files, reorders them, edits one in the preview, presses Skip, and all 10 chapters appear with the correct titles and order.

---

## Phase 3 — Engagement & moderation (MVP launch)

**Goal:** finish every P0 requirement so the site can open to the public safely.

| req_id | Scope in this phase |
|---|---|
| 012 | Like novels, comment on chapters (guest → Google sign-in → back to the same page) |
| 013 | Admin: ban / delete novels and chapters; per-novel and site-wide user bans; email blocklist; ban durations + automatic expiry |
| 008 (rest) | Home: "Liked novels recently updated" and "Recommended" (5 most liked + 5 most read, 30-day window, hourly recompute) |
| 017 (part) | Admin dashboard: moderation, user list with copyable email, tag list management |
| 029 | Writer restores a deleted novel / chapter within 3 days (added 2026-12-08) |
| 030 | Responsive layout: every page checked at 360 / 768 / 1440 px (added 2026-12-08) |

**Also:** start recording `ChapterRead` (needed for Recommended) and `SiteVisit` (needed for Phase 5 stats), so data has built up by then.

**New dependencies:** none. Background jobs (ban clean-up, ranking recompute) use a small runner in `api/jobs.py` plus a `scheduler` service in Docker Compose (decided 2026-12-08). Jobs are plain functions, so Celery + Redis can replace the runner later without touching them.

**Done when:** all P0 reqs (001–014) pass their acceptance criteria → **MVP launch**.

**MVP check (2026-12-08):** every TC of req 001–014, 028, 029 and 030 has a test and passes (backend, Vitest, Playwright). The TCs still without tests belong to Phase 4–5 (017-03, 017-06, 018-01/05, 019, 020-04..09). Known gap: an admin cannot unban content from the UI yet (banned content is 404 for admins too); the API works, and the UI comes with Reports (req_024, Phase 4). *Closed in Phase 4 Part 6: the Banned tab on `/admin`.*

---

## Phase 4 — Discovery & community

**Goal:** readers can find novels easily and interact more.

| req_id | Scope in this phase |
|---|---|
| 015 | Search by title: word-based ranking with PyThaiNLP for Thai |
| 020 | Tags: admin-managed list (romance, comedy, glue, drama), writer picks tags, 7-day cooldown, filter by tag |
| 016 | Writer info page |
| 021 | Liked novels list page |
| 018 | Edit / delete own comments; admin deletes any comment |
| 024 | Report novels / chapters / comments → admin review queue |
| 006 (more) | Reader page: sticky toolbar (Previous · Contents · Next), Contents pop-up, header that hides on scroll down with Novel info (added 2026-12-08, done first) |
| 031 | Profile page (avatar in the header → `/profile`): edit display name, role switch moved here from the header, account info (added 2026-12-08) |

**New dependencies:** `pythainlp` (approved 2026-12-08; version and its dependencies checked with `pip-audit` before it is added in Part 3).

**Order of work (one PR each, decided 2026-12-08):**

| Part | req | Scope |
|---|---|---|
| 1 | 031 | Profile page: avatar in the header → `/profile`, edit display name (`PATCH /me/` validation), role switch moved from the header |
| 2 | 020 (rest) | `PUT /novels/{id}/tags/` (7-day cooldown), `GET /novels/` list with filters (`tags`, `writer`, `type`, `status`, `sort`); tag picker on the novel form; tags on novel pages / cards link to the filtered list |
| 3 | 015 | `title_tokens` + backfill migration, PyThaiNLP (`newmm`) tokeniser; candidates filtered in PostgreSQL through the ORM (array overlap), ranked in Python (more words → same order → closer together; at most 500 candidates); `/search` page with tag filter; search box in the header (icon on mobile) |
| 4 | 016, 021 | `GET /writers/{id}/` + `/writers/:id` (linked from the Writer field on the novel page); `GET /me/likes/` + `/likes` (linked from the Profile page) — done 2026-12-10 |
| 5 | 018 (rest) | `PATCH /comments/{id}/` (`is_edited`), Edit button and "(edited)" label — done 2026-12-10 |
| 6 | 024 | `Report` model, `POST /reports/` (one open report per user per item → 409; 10 per hour per user; reason 1–500 chars), admin review queue, admin **Unban** in the UI (Phase 3 gap). Decided 2026-12-14: a **Banned** tab on `/admin` lists banned novels / chapters (`GET /admin/banned-content/`) instead of letting admins open banned pages; reporting a target the user cannot see → 400; a resolved report can be reported again |
| 7 | 028, 030 | Phase close: security re-check (new write endpoints in `ACCESS_MATRIX`, throttles, `pip-audit`), new pages in `responsive.spec.js`, "Done when" check — done 2026-12-14 |

Display name (req_031): used everywhere (comments, writer name, Writer page), 1–50 characters, can be changed any time (no cooldown).

**Done when:** searching a Thai title with no spaces returns the right novel first, and filtering by a tag combined with search works.

**Phase 4 check (2026-12-14):** done. Every TC of the Phase 4 reqs (006 more, 015, 016, 018, 020, 021, 024, 031) has a test and passes (backend, Vitest, Playwright); the "Done when" flow is TC-015-12. Security re-check (Part 7): every write endpoint is in `ACCESS_MATRIX` / admin routes; per-user limits on public writes (comments, likes, reports 10/hour, `PATCH /me/` 10/hour, TC-028-21); `pip-audit` / `npm audit` clean in CI. Guest limit can be raised for test stacks only with `DJANGO_THROTTLE_ANON` (TC-028-22; CI uses `1000/min`). Every page and admin tab is in `responsive.spec.js` (plus `/banned` and the Report dialog, TC-030-03). TCs still without tests belong to Phase 5 (017-03, 017-06, 019, 022, 023, 025–027, 032).

---

## Phase 5 — Writer tools, analytics & polish

**Goal:** writer productivity, admin insight, and the remaining P2 features.

| req_id | Scope in this phase |
|---|---|
| 022 | Scheduled publishing: single chapter (now → +3 days) and batch modes (now / same time / fixed interval, max 7 chapters, ≤ 2 days / 48 h / 2880 min) |
| 023 | Chapter drafts |
| 032 | Chapter numbers (default run number, decimals like 1.1, unique per novel) and reordering chapters with Sort by chapter number (added 2026-12-09) |
| 019 | Admin statistics: website traffic (day / week / month), user counts by type |
| 025 | Content rating 18+ with one-click confirmation |
| 026 | Dark / Light theme (default = system theme; saved in browser or account). Components already use semantic colour tokens (2026-12-08), so dark mode is a second set of token values in `src/index.css` |
| 027 | Discourage copying on the Chapter reader page |
| 017 (rest) | Theme setting on the Profile page (req_031); scheduled chapters and drafts in the Writer dashboard; stats in the Admin dashboard |

**Done when:** every req (001–027) passes its acceptance criteria.

---

## Dependencies between phases

- Phase 2 needs the editor and chapter model from Phase 1.
- Phase 3 Recommended needs `ChapterRead`; Phase 5 stats need `SiteVisit` → both start recording in Phase 3.
- Phase 4 tag filter needs the tag list management built in Phase 3's Admin dashboard.
- Phase 5 scheduling reuses the job runner added in Phase 3.
