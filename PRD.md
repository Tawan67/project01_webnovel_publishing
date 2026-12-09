# PRD — SpiralNovel (Web Novel Publishing Platform)

| | |
|---|---|
| Product name | **SpiralNovel** (decided 2026-12-09; logo and look in `DESIGN.md`) |
| Project | project-01-webnovel-translate-public |
| Status | Draft v0.9 |
| Last updated | 2026-12-08 |
| Stack | Django 6.1 + PostgreSQL 17 (backend), React 19 + Vite (frontend), Docker Compose — see `CLAUDE.md` |

---

## 1. Overview

A website where writers publish web novels (original or translated) chapter by chapter, and readers read, like and comment on them. Admins moderate content and users and view platform statistics.

## 2. User Roles

| Role | Summary |
|---|---|
| Guest | Not signed in. Can browse and read. |
| Reader | Signed in with Google. Can read, like novels, comment on chapters, view their liked list. |
| Writer | Same account as Reader, switched to Writer role. Everything a Reader can do, plus create novels and manage chapters of their own novels. |
| Admin | Moderates novels, chapters, comments and users; views all back-office statistics. |

## 3. Requirement Format

- **req_id** — ordered by importance for building an online novel publishing site (001 = most important).
- **Priority** — P0 = needed for launch (MVP), P1 = important soon after, P2 = nice to have.
- **Source** — the original requirement number this came from. `new` = added after review.

### Global conventions
- **Time zone:** the backend stores and processes all times in **UTC**. The frontend shows every time in **UTC+7 (Asia/Bangkok)**, and every time the user enters is treated as UTC+7 and converted to UTC by the backend.

## 4. Requirements Summary

| req_id | Title | Priority | Source |
|---|---|---|---|
| 001 | Web novel publishing website | P0 | 1 |
| 002 | Sign-up / sign-in with Google OAuth 2.0 + redirect back | P0 | 2.1, 2.2 |
| 003 | Reader ⇄ Writer role switch; Writer creates novels & adds chapters | P0 | 2.2 |
| 004 | Chapter upload — Mode 1: manual editor + preview | P0 | 8 |
| 005 | Chapter upload — Mode 2: multi-file upload + preview & Skip | P0 | 8 |
| 006 | Chapter reader page | P0 | 4 |
| 007 | Novel info page | P0 | 4, new |
| 008 | Home page | P0 | 4 |
| 009 | Writer: edit & delete own novels and chapters | P0 | new |
| 010 | Images inside chapters | P0 | 6 |
| 011 | Novel cover image | P0 | 5 |
| 012 | Reader: like novels & comment on chapters | P0 | 2.1 |
| 013 | Admin: moderation, per-novel & site-wide bans | P0 | 2.3, new |
| 014 | Extensibility: API-first, versioned API, modular apps (non-functional) | P0 | 11 |
| 015 | Search page | P1 | 4 |
| 016 | Writer info page | P1 | 4 |
| 017 | Additional pages (Sign-in, Writer dashboard, Admin dashboard, Settings) | P1 | new |
| 018 | Edit & delete comments | P1 | new |
| 019 | Admin: back-office statistics | P1 | 2.3 |
| 020 | Novel tags & tag filter | P1 | 3 |
| 021 | Liked novels list | P1 | 10 |
| 022 | Scheduled chapter publishing | P1 | 9 |
| 023 | Chapter drafts | P1 | new |
| 024 | Report content | P1 | new |
| 025 | Content rating (e.g. 18+) | P2 | new |
| 026 | Dark / Light theme | P2 | 7 |
| 027 | Discourage copying on the chapter reader page | P2 | 12 |
| 028 | Security baseline — OWASP Top 10:2025 (non-functional) | P0 | new |
| 029 | Writer: restore a deleted novel or chapter within 3 days | P1 | new |
| 030 | Responsive layout: mobile to desktop (non-functional) | P0 | new |
| 031 | Profile page: display name, role switch, account info | P1 | new |
| 032 | Chapter numbers (int or decimal, e.g. 1.1) and reordering published chapters | P1 | new |

---

## 5. Requirements Detail

### req_001 — Web novel publishing website
**Priority:** P0 · **Source:** 1

The product is a website for publishing web novels. A novel is made of ordered chapters; each novel belongs to one writer.

**Acceptance criteria**
- Anyone (including guests) can open the site and read published chapters.
- Novels and chapters are created by writers and shown to readers.

---

### req_002 — Sign-up / sign-in with Google OAuth 2.0 + redirect back
**Priority:** P0 · **Source:** 2.1, 2.2

- The only sign-up / sign-in method is **Google OAuth 2.0**. There are **no passwords** on the site.
- The account's **email** comes from the Google account. The site sends no email notifications; admins can view and copy users' emails to contact them (req_017).
- The same button handles both cases: a new user is signed up, an existing user is signed in.
- When a guest tries to like or comment (req_012), they are redirected to Google sign-in and, after success, returned to the **same novel page** they came from.

**Acceptance criteria**
- After Google sign-in, the user lands back on the page that triggered it.
- Every account has the email from its Google account.
- No password field exists anywhere on the site.

---

### req_003 — Reader ⇄ Writer role switch; Writer creates novels & adds chapters
**Priority:** P0 · **Source:** 2.2

- Every signed-in account starts as a **Reader**.
- From their **Profile page** (req_031), a signed-in user can switch their role between **Reader** and **Writer** at any time with one click (no extra sign-up). *(Changed 2026-12-08: the switch used to be on the Home page / site header.)*
- A Writer has every Reader permission (inherits Reader).
- A Writer can create novels.
- A Writer can add new chapters to **their own** novels only.

**Acceptance criteria**
- The role switch is on the Profile page (only signed-in users can open it), and takes effect immediately without a reload.
- Writer-only features (create novel, upload chapters, Writer dashboard) are available only while the role is Writer (enforced by the backend).
- Switching back to Reader does not delete the user's novels; they stay published.
- Admin is not selectable through the switch.
- A writer cannot add chapters to a novel they do not own (enforced by the backend, not only the UI).

---

### req_004 — Chapter upload — Mode 1: manual editor + preview
**Priority:** P0 · **Source:** 8

1. Writer enters the chapter title and content.
2. Writer chooses where images are placed in the content.
3. Writer clicks Upload → a **preview** shows exactly how the chapter will look on the site.
4. Writer clicks **Confirm** → the chapter is published.

**Acceptance criteria**
- Nothing is published without passing through the preview and Confirm.
- The preview matches the final rendering on the Chapter reader page.
- Confirm and Back to editing stay on screen while the writer scrolls the preview (a bar fixed to the bottom of the screen).
- **Unsaved work is not lost:** what the writer typed is kept in the browser tab (`sessionStorage`) as they type. Leaving the page and coming back in the same tab brings it back with a "Restored your unsaved draft" notice and a **Discard** button. It is removed on Confirm, Discard, sign-out or when the tab is closed.
- Closing or reloading the tab with unsaved changes asks the browser's "Leave site?" confirmation.

---

### req_005 — Chapter upload — Mode 2: multi-file upload + preview & Skip
**Priority:** P0 · **Source:** 8

1. Writer uploads one or **multiple** `.txt` or `.docx` files at once. (Legacy `.doc` is not supported — users save as `.docx` first.)
2. For each file: **file name = chapter title**, **file content = chapter content**.
3. Before publishing, a preview of every chapter is shown. The writer can check each chapter one by one and **edit** it.
4. Writer can click **"Skip"** to skip reviewing the remaining chapters and upload all of them immediately.
5. **Chapter order** of the batch:
   - **Default:** the order the files were uploaded.
   - **Alphabetical:** sort by file name (natural sort, so `Ch 2` comes before `Ch 10`).
   - **Manual:** the writer drags chapters into any order.

**Acceptance criteria**
- Chapters are published in the order shown in the preview (upload order unless the writer changed it).
- Only `.txt` and `.docx` files are accepted; other types are rejected with a clear message.
- Each uploaded file becomes exactly one chapter, titled with its file name (without extension).
- Edits made in the preview are what gets published.
- Skip publishes all remaining chapters without further review.
- While reviewing, **Looks good — next / done, Edit, Back to list and Skip** stay on screen (a bar fixed to the bottom of the screen), so the writer never has to scroll to the end of a long chapter. Save / Cancel do the same while editing.
- **Unsaved work is not lost:** an uploaded batch stays on the server until it is published or cancelled. The browser tab remembers it (`sessionStorage`), so leaving the page and coming back in the same tab continues the same batch (order and edits kept), including a chapter edit that was not saved yet. Files chosen but not uploaded cannot be kept by the browser.
- Closing or reloading the tab with files chosen or a batch open asks the browser's "Leave site?" confirmation.

---

### req_006 — Chapter reader page
**Priority:** P0 · **Source:** 4

- Shows the content of a single chapter, including its images (req_010).
- Has **previous / next chapter** navigation.
- A **reader toolbar** stays at the bottom of the screen while reading (sticky): **Previous**, **Contents** and **Next**. When there is no previous / next chapter, that button stays in place but is disabled.
- On the reader page the **site header** hides while the reader scrolls down and comes back as soon as they scroll up (or tab into it), so a 360 px screen keeps as much room for text as possible. It has an extra **Novel info** button (opens the novel page). On other pages the header is not sticky.
- **Contents** opens a pop-up listing every published chapter of the novel in order, with the current chapter highlighted and scrolled into view. Choosing a chapter opens it; Esc, Close or a click outside closes the pop-up.
- Previous / next links also appear at the end of the chapter, before the comments.

**Acceptance criteria**
- The toolbar is visible without scrolling anywhere in a long chapter, at 360 and 1440 px, and never causes horizontal scrolling (req_030).
- Scrolling down hides the site header; scrolling up shows it again with Novel info, at 360 and 1440 px.
- Contents lists the same chapters as the novel page, and choosing one opens that chapter.

---

### req_007 — Novel info page
**Priority:** P0 · **Source:** 4, new

Shows:
- Cover (req_011), title, tags (req_020)
- Type (e.g. Translated / Original)
- Related links
- Illustrator
- Author name
- **Status** (ongoing / completed) — new
- **Synopsis** — new
- **Chapter list** with links to each chapter — new
  - Chapters the viewer has already opened are marked **"✓ Read"** and their title is dimmed (added 2026-12-10). Signed-in users: by account; guests: by browser (the `anon_id` cookie). "Read" means the chapter page was opened, not read to the end. The reader page's Contents pop-up (req_006) shows the same mark, except on the chapter being read (already highlighted).
- **For translated novels only** (shown when Type = Translated) — new:
  - Original title
  - Original language
  - Translator (defaults to the writer's display name, editable)

**Acceptance criteria**
- The translated-novel fields appear on the page only when Type = Translated.
- When creating / editing a novel, the writer sees these fields only after choosing Type = Translated.
- After opening a chapter, going back to the novel page shows that chapter as "✓ Read"; other viewers do not see the mark.

---

### req_008 — Home page
**Priority:** P0 · **Source:** 4

Sections:
- Recently updated novels
- Recommended novels (rules below)
- Recently updated novels from the signed-in user's liked list (hidden for guests)
- (The Reader ⇄ Writer role switch moved to the Profile page, req_031.)

**Recommended novels — selection rules**
1. Take the **5 novels with the most likes**.
2. Take the **5 novels with the most reads (views)**, **excluding** any novel already picked in step 1.
3. Show both groups — up to 10 different novels, no duplicates. Most-liked has priority.
- Banned / deleted novels and 18+ novels for users who have not confirmed age are excluded.

**How likes and reads are counted for recommendations**
- **Time window:** rolling **last 30 days** — likes given in the last 30 days and reads in the last 30 days. If fewer than 5 novels qualify in a group, fill the rest from all-time totals.
- **Reads (views):** one read = one **unique viewer** opening a **chapter**, counted at most **once per 24 hours** per viewer per chapter. A viewer is the signed-in user, or for guests an anonymous browser ID (cookie). A novel's reads = sum of its chapters' reads.
- **Likes:** one like per user per novel (unlike removes it).
- **Ties:** the novel with the most recent chapter update ranks higher.
- **All-time totals** (reads, likes) are also kept and shown on the Novel info page.
- Rankings are recalculated periodically (e.g. every hour), not on every request.

**Acceptance criteria**
- A novel in the most-liked group never appears again in the most-read group; the most-read group takes the next novel down the ranking instead.
- Refreshing the same chapter many times within 24 hours counts as one read.

---

### req_009 — Writer: edit & delete own novels and chapters
**Priority:** P0 · **Source:** new

- A writer can edit and delete their own novels (info, cover, status, synopsis, …).
- A writer can edit and delete their own chapters.

**Acceptance criteria**
- A writer cannot edit or delete another writer's novels or chapters (enforced by the backend).
- Deleting a novel removes access to all its chapters.

---

### req_010 — Images inside chapters
**Priority:** P0 · **Source:** 6

- Chapters can contain images.
- An image is never wider than the screen (it scales down to fit the viewport width).
- **Upload limits:** formats **JPG, PNG, WebP** only; max **5 MB** per image.

**Acceptance criteria**
- On any screen size (mobile to desktop), chapter images do not cause horizontal scrolling.
- Other file types, or images over 5 MB, are rejected with a clear message.

---

### req_011 — Novel cover image
**Priority:** P0 · **Source:** 5

- A novel can have a cover image.
- The cover is shown on pages that list novels for selection (Home, Search, Writer info, Liked list) and on the Novel info page.
- **Upload limits:** formats **JPG, PNG, WebP** only; max **2 MB**; recommended ratio **2:3** (e.g. 600 × 900 px). Covers are shown cropped to 2:3 so all novel cards line up.
- **Default cover:** if no cover is uploaded, a site-wide placeholder cover is shown.

**Acceptance criteria**
- Other file types, or covers over 2 MB, are rejected with a clear message.
- A novel without a cover shows the placeholder everywhere a cover would appear.

---

### req_012 — Reader: like novels & comment on chapters
**Priority:** P0 · **Source:** 2.1

- A signed-in reader can like a novel (and unlike it).
- A signed-in reader can comment on a chapter.
- Guests who try either are sent through req_002.

---

### req_013 — Admin: moderation, per-novel & site-wide bans
**Priority:** P0 · **Source:** 2.3, new

- An admin can ban or delete **any** novel, or **any** chapter of any novel.
- An admin can ban a Reader or Writer from **specific** novels. A per-novel ban blocks **both reading and writing**: the user cannot open the novel's chapters, and cannot add chapters, comment on or like that novel.
- An admin can ban a user **site-wide** (whole account):
  - The user is signed out and can no longer sign in.
  - The account's **email is blocklisted**: signing up again with the same Google email is rejected.
  - The user's novels, chapters and comments are hidden from the site (not deleted, so an unban can restore them).
- **Ban duration** (both per-novel and site-wide): the admin chooses a duration when banning — a number of days (e.g. 7, 30) or **permanent**.
  - A timed ban is **lifted automatically** when it expires (times in UTC, shown in UTC+7 — see Global conventions).
  - A permanent ban stays until an admin lifts it.
- An admin can lift any ban early (per-novel or site-wide); lifting or expiry of a site-wide ban also removes the email from the blocklist.
- The banned user sees the ban end date (or "permanent") when they try to sign in or open the novel.

**Acceptance criteria**
- A banned novel / chapter is not visible to readers.
- A user banned from a novel cannot read it, add chapters to it, comment on it or like it (enforced by the backend).
- A site-wide banned user cannot sign in, and a new sign-up with the same email is rejected with a message.
- A timed ban expires on its own at the end date; the user can then sign in / read the novel again without admin action.
- Known limitation: a banned person can still sign up with a **different** Google account.
- Only admins can access these functions.

---

### req_014 — Extensibility: API-first, versioned API, modular apps (non-functional)
**Priority:** P0 · **Source:** 11

The system must be able to support new features in the future without major rewrites. This is achieved through the following architecture rules:

- **API-first:** the backend exposes a REST API built with **Django REST Framework**; the frontend communicates with the backend **only** through this API.
- **Versioned API:** all endpoints live under `/api/v1/`. Breaking changes go to a new version (`/api/v2/`) while the old version keeps working.
- **One Django app per domain:** e.g. `accounts`, `novels`, `chapters`, `social` (likes & comments), `moderation`, `stats`. Each app owns its models, serializers, views, URLs and tests.
- **Loose coupling:** apps talk to each other through clear interfaces (services / signals), not by reaching into each other's internals.

**Acceptance criteria**
- Every endpoint is under `/api/v1/`.
- No frontend code reads data except through the API.
- A new feature can be added as a new Django app (plus frontend pages) without changing unrelated apps.

---

### req_015 — Search page
**Priority:** P1 · **Source:** 4

- Users search novels **by title** (combinable with the tag filter, req_020).
- **Dictionary search:** the input is split into words; a novel matches if its title contains any of the words.
  - Thai text has no spaces between words, so both the query and the titles are split into words with a Thai word segmenter (**PyThaiNLP**). English / other text is split on spaces.
  - Titles are segmented when the novel is saved (stored as search tokens), not on every search.
- **Ranking:**
  1. Titles containing **more of the query words** rank higher.
  2. Among those, titles where the words appear **in the same order and closest together** rank higher.

**Acceptance criteria**
- Searching `dark magic academy` ranks "Dark Magic Academy" above "Academy of Dark Arts and Magic", which ranks above "Dark Night".
- Search is case-insensitive.
- Searching a Thai phrase (e.g. `ระบบเวทมนตร์`) matches titles containing its words (`ระบบ`, `เวทมนตร์`) even without spaces.

---

### req_016 — Writer info page
**Priority:** P1 · **Source:** 4

- Shows all works by the selected writer.

---

### req_017 — Additional pages
**Priority:** P1 · **Source:** new

| Page | Content |
|---|---|
| Sign-in / Sign-up | "Continue with Google" button (req_002) |
| Writer dashboard | My novels, create novel, upload chapters (req_004, req_005), scheduled chapters (req_022), drafts (req_023) |
| Admin dashboard | Moderation (req_013), reports (req_024), statistics (req_019), tag list management (req_020), user list with each user's email (viewable and one-click copy) |
| Profile (account settings) | See req_031: display name, role switch, email (from Google, read-only), theme (req_026) |

(The Liked list page is covered by req_021.)

---

### req_018 — Edit & delete comments
**Priority:** P1 · **Source:** new

- Users can edit and delete their own comments.
- Admins can delete any comment.

---

### req_019 — Admin: back-office statistics
**Priority:** P1 · **Source:** 2.3

- An admin can view **all** back-office statistics, including at least:
  - **Website traffic:** number of visits / unique visitors per day, week and month.
  - **Users by type:** total accounts, and how many are currently Reader, Writer and Admin.

---

### req_020 — Novel tags & tag filter
**Priority:** P1 · **Source:** 3

- Tags describe **what the novel's content is about** (genre / theme).
- The **tag list** is managed by **admins** (add / remove tags). Initial tags: `romance`, `comedy`, `glue`, `drama`. (`glue` — Thai slang "กาว": absurd, wildly over-the-top humor.)
- Writers pick tags for their own novels **only from that list**; only the writer who owns the novel can set its tags.
- The writer can add or remove tags on a novel, with a **7-day cooldown per novel**.
- Users can filter novels by tag.

**Acceptance criteria**
- Writers cannot create new tags; only admins can.
- Removing a tag from the list removes it from all novels.
- Only the owner can change a novel's tags.
- After a tag change, further tag changes on that novel are blocked for 7 days (enforced by the backend); the UI shows when changes are allowed again.
- Filtering by a tag returns only novels with that tag.

---

### req_021 — Liked novels list
**Priority:** P1 · **Source:** 10

- A signed-in reader can open a page listing all novels they have liked.

---

### req_022 — Scheduled chapter publishing
**Priority:** P1 · **Source:** 9

- A writer can upload a chapter and choose when it is published, within **now → 3 days later**.
- The time is entered as **day offset (+0, +1, +2, +3) + hour + minute**, in **UTC+7**; the backend converts it to UTC (see Global conventions).

**Scheduling a batch (Mode 2 upload, req_005)** — the writer picks one of:
1. **Publish now** — all chapters are published immediately.
2. **Same time (default)** — all chapters are published together at one scheduled time.
3. **Fixed interval** — the first chapter is published at the base time, and each following chapter one interval later.
   - Input: **base** = day offset + hour + minute (as above), **interval** = a number in **one unit only** — days **or** hours **or** minutes (no mixing, e.g. not "1 day 2 hours").
   - Interval range: at least 1 unit, at most **2 days / 48 hours / 2880 minutes**.
   - Example: base = day +0, 17:30; interval = 1 day → chapter 1 today 17:30, chapter 2 tomorrow 17:30, chapter 3 the day after, …
   - Limited to **max 7 chapters** per batch in this mode.
   - The now → +3 days limit applies to the **base time**; later chapters may fall after it.

**Acceptance criteria**
- A scheduled chapter is not visible to readers before its publish time and becomes visible automatically at that time.
- Base times outside the now → +3 days range are rejected.
- Fixed interval mode rejects a batch of more than 7 chapters.
- Fixed interval mode rejects an interval of 0, a mixed-unit interval, or one above 2 days / 48 hours / 2880 minutes.
- Example: base = day +0, 20:00, interval = 90 minutes → chapters at 20:00, 21:30, 23:00, …
- Publish now makes every chapter visible immediately.
- A writer entering 20:00 (UTC+7) sees the chapter published at 20:00 Bangkok time (13:00 UTC in the database).

---

### req_023 — Chapter drafts
**Priority:** P1 · **Source:** new

- A writer can save a chapter as a draft without publishing it, and publish it later.
- Drafts are visible only to the owning writer.

---

### req_024 — Report content
**Priority:** P1 · **Source:** new

- Signed-in users can report a novel, chapter or comment, with a reason.
- Reports appear in the Admin dashboard for review.

---

### req_025 — Content rating
**Priority:** P2 · **Source:** new

- A writer marks a novel's content rating (e.g. General / 18+).
- 18+ novels are labelled and require a one-click confirmation ("I am 18 or older") before reading. No other age verification.

---

### req_026 — Dark / Light theme
**Priority:** P2 · **Source:** 7

- Users can choose between dark mode and light mode for the website.
- **Default:** follows the device's system theme until the user picks one.
- **Saving the choice:** guests — saved in the browser; signed-in users — saved to their account, so it follows them across devices.

**Acceptance criteria**
- A first-time visitor on a device set to dark mode sees the dark theme.
- A signed-in user's chosen theme is applied on another device after signing in.
- No flash of the wrong theme on page load in a browser that has opened the site before. In a browser that has never opened the site, a signed-in user's account theme is applied as soon as their account loads; one switch is accepted there, because the SPA has no server rendering.

---

### req_027 — Discourage copying on the chapter reader page
**Priority:** P2 · **Source:** 12

- The Chapter reader page **discourages** readers and writers from copying chapter text: text selection, right-click menu, copy shortcuts (Ctrl/Cmd + C) and drag are disabled.
- This is a deterrent for casual users only. It cannot fully prevent copying (dev tools, the API, screenshots), and the product does not claim it does.

**Acceptance criteria**
- On the Chapter reader page, users cannot select text or copy it with the mouse, context menu or keyboard shortcuts.
- Other pages (e.g. Novel info, comments) are not affected.

---

### req_028 — Security baseline: OWASP Top 10:2025 (non-functional)
**Priority:** P0 · **Source:** new

Every endpoint must follow the rules below. They map to the **OWASP Top 10:2025** categories. New endpoints inherit them through the shared `api/` layer (permissions, error handler, throttling, logging), and the TC-028 tests check them.

| OWASP 2025 | Rule for this site |
|---|---|
| **A01 Broken Access Control** | Deny by default: endpoints need sign-in unless they are explicitly public. Every write endpoint checks role and ownership **in the backend**: guest → 401; wrong role / not owner → 403. Clients cannot set server-owned fields (`writer`, `state`, counters, `is_admin`, `active_role` via PATCH, `email`). Hidden content returns 404. Redirects go only to relative paths on this site (req_002). User-entered links are `http` / `https` only. The server never fetches user-supplied URLs, so there is no SSRF surface. |
| **A02 Security Misconfiguration** | `DEBUG` is off unless `DJANGO_DEBUG=1`, and the app refuses to start without `DJANGO_SECRET_KEY` when `DEBUG` is off. `ALLOWED_HOSTS` comes from env and is never `*`. Security headers are on: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin`. The API renders JSON only (no browsable API), unknown API URLs return the JSON error shape (no debug pages), and there is no CORS (same origin only). nginx serves the SPA with a strict Content-Security-Policy (`'self'` only, plus Google avatar images), `frame-ancestors 'none'`, the same headers as above, a `Permissions-Policy`, and `server_tokens off`. |
| **A03 Software Supply Chain Failures** | Every dependency is pinned (`==` / lockfile) and new ones need approval (`CLAUDE.md`). CI audits dependencies on every push / PR (`pip-audit` for the backend, `npm audit` for frontend and e2e) and fails on any known vulnerability. |
| **A04 Cryptographic Failures** | Secrets come only from env and are never logged or committed. Google sign-in only, so there are no user passwords to store. In production over HTTPS (`DJANGO_SECURE_HTTPS=1`): `Secure` session and CSRF cookies, HSTS, and `X-Forwarded-Proto` is trusted. Public responses never contain another user's email. |
| **A05 Injection** | The database is reached only through the Django ORM (parameterised queries); raw SQL (`.raw()`, `.extra()`, `cursor()`, `RawSQL`) is not allowed in app code. Path ids are integer-typed and all input goes through serializers. Injection payloads are stored and returned as plain text. Chapter HTML is sanitised with `nh3` (req_004). |
| **A06 Insecure Design** | Rate limits: guests 120 requests/min per IP, signed-in users 300/min per user; stricter per-user limits on writes other people see: posting comments 5/min, like / unlike 30/min → 429 `THROTTLED`. `/health/` is not limited. Counters live in a shared Redis cache, so the limits hold across backend processes. Input size limits: `synopsis` ≤ 5000 chars, ≤ 10 related links, chapter `title` ≤ 300 and `content_html` ≤ 200 000 chars, page size ≤ 50, request body ≤ 2.5 MB (Django default). |
| **A07 Authentication Failures** | Google OAuth only, with a `state` check; there is no password login. The session key rotates on sign-in (no session fixation). Logout invalidates the session server-side. A deactivated user's existing session stops working. Session cookie: `HttpOnly`, `SameSite=Lax`. The Django admin password login locks an IP out after 5 failed attempts for 15 minutes (429). |
| **A08 Software or Data Integrity Failures** | Every state-changing request from a signed-in browser needs the CSRF token, and a foreign `Origin` is rejected. Request bodies are JSON or multipart only (no pickle / YAML deserialisation). Database changes go through committed migrations. |
| **A09 Security Logging and Alerting Failures** | Security events go to the `security` logger (container stdout): sign-in / sign-in failure / sign-out, every 401 / 403 / 429, role switches, novel and chapter deletions and restores, every admin action (bans and lifts, content ban / unban / delete, comment deletion, tag changes) and admin rights given or taken away. Each entry has the user id, client IP, method and path, but never emails, tokens or cookies. Server errors (500) are logged with a traceback. |
| **A10 Mishandling of Exceptional Conditions** | Unexpected errors return 500 `INTERNAL_ERROR` in the standard error shape, with no stack trace or internal message. Permission checks fail closed (they raise instead of falling through). |

**Acceptance criteria**
- All TC-028 test cases pass in CI.
- A new write endpoint cannot be added without being listed in the access-control test matrix (TC-028-01 fails otherwise).
- `pip-audit` and `npm audit` report no known vulnerabilities when a phase closes.

**Out of scope for now:** TLS termination and HTTPS redirects (handled by the production host / load balancer); log shipping and alerting (logs go to container stdout).

---

### req_029 — Writer: restore a deleted novel or chapter within 3 days
**Priority:** P1 · **Source:** new (decided 2026-12-08)

- When a writer deletes their own novel or chapter (req_009), it can be **restored for 3 days (72 hours)** after the deletion.
- The Writer dashboard lists the writer's recently deleted novels; the novel page (owner, Writer role) lists its recently deleted chapters. Each shows until when it can be restored (UTC+7) and a **Restore** button.
- Restoring brings it back exactly as it was: chapters, status, likes, reads and comments. Restoring a novel does **not** bring back chapters that were deleted on their own before it; those keep their own 3-day window.
- A chapter can be restored only while its novel is not deleted (restore the novel first).
- Content **deleted by an admin** (req_013) cannot be restored by the writer, and is not listed.
- After 3 days the item stays hidden for good. The data is **kept** (not purged) so admins can still review it (e.g. for reports, req_024).

**Acceptance criteria**
- Restore within 72 h of deletion works; after 72 h it is rejected (409 `RESTORE_EXPIRED`) and the item is no longer listed.
- Only the owner (in the Writer role) can restore (enforced by the backend).
- A restored novel / chapter is visible to readers again exactly as before.

---

### req_030 — Responsive layout: mobile to desktop (non-functional)
**Priority:** P0 · **Source:** new (decided 2026-12-08)

Every page must be usable on any screen from a **360 px wide phone** to a desktop. It applies to every page that exists now and every page added later.

- No horizontal scrolling of the page at 360, 768 or 1440 px, even with long unbroken text (titles, names, URLs, comments, Thai text without spaces). Long words wrap.
- Content that cannot shrink (e.g. a wide table) scrolls inside its own box, never the whole page. Chapter images follow req_010.
- The header (site name, Sign in / Dashboard / Admin, role switch, Sign out) stays inside the screen at 360 px; nothing is cut off.
- Every action can be done by touch: no action is available only on hover.
- The layout is built mobile-first with Tailwind breakpoints (`sm:` / `md:` / `lg:`); see `CLAUDE.md`.

**Acceptance criteria**
- All TC-030 test cases pass in CI.
- A new page is added to the TC-030-01 page list in the same change that adds the page.

---

### req_031 — Profile page: display name, role switch, account info
**Priority:** P1 · **Source:** new (decided 2026-12-08)

- A signed-in user's **avatar** (Google picture, or the first letter of their display name when there is none) sits at the **top right of the site header**. Clicking it opens their **Profile page** (`/profile`).
- The Profile page has a **Back** button that returns to the page the user came from (Home when the page was opened directly).
- The Profile page shows:
  - avatar, **display name**, email (from Google, read-only) and "Member since" date (UTC+7);
  - the **Reader ⇄ Writer role switch** (req_003). It moves here from the site header; the header keeps the Dashboard link for Writers and the Admin link for admins (display name and Sign out also leave the header);
  - an **Edit display name** form;
  - **Sign out**;
  - the theme setting, once req_026 is built (Phase 5).
- **Display name** is the name other people see: next to the user's comments (req_012), and as the writer name on novels and the Writer info page (req_016). It is not unique, and changing it updates it everywhere, including old comments.
  - 1–50 characters after trimming spaces; empty or longer → error shown under the field.
  - Saved as plain text (never rendered as HTML).
- Guests opening `/profile` go to the sign-in page and come back to `/profile` afterwards (req_002).

**Acceptance criteria**
- The avatar in the header opens the Profile page; guests see "Sign in" instead.
- The role switch works from the Profile page and is no longer in the header.
- A changed display name appears on the user's existing and new comments right away.
- Invalid display names are rejected by the backend (`400 VALIDATION_ERROR`), not only by the form.

---

### req_032 — Chapter numbers and reordering chapters
**Priority:** P1 · **Source:** new (decided 2026-12-09)

**Chapter number**
- Every chapter has a **chapter number** shown to readers, so they know which chapter it is: on the reader page ("Chapter 12"), in the chapter list of the novel page and in the Contents pop-up (req_006).
- It is a whole number or a decimal, e.g. `12` or `1.1` for a special / side chapter: `0`–`99999.99`, at most 2 decimal places. Shown without trailing zeros (`1.10` → `1.1`, `3.00` → `3`).
- **Default = run number:** the next whole number after the highest number in the novel (chapters `1, 2, 2.1` → next is `3`; first chapter → `1`). The writer can change it when writing (Mode 1, req_004), in the Mode 2 preview (req_005) and when editing a chapter (req_009).
- Unique within a novel (deleted chapters do not count). A duplicate is rejected with a clear message.
- Mode 2: the batch's chapters get run numbers in the shown order. When the batch order changes, the numbers are run again in the new order (edit special numbers after ordering).
- A restored chapter (req_029) keeps its number if it is free. If the number is taken (say `x`), it gets `x + 0.1`. If that is taken too, it tries `x + 0.2`, `x + 0.3` … and so on. If none of these is free, it gets the next run number. The writer then sees a notice: "Chapter number x is already used; this chapter was restored as x.1. You may want to change it." with an **Edit number** button. If the writer ignores it, the new number stays.
- Existing chapters get `1, 2, 3 …` in their current order when this is released.

**Reordering**
- The owner (Writer role) can change the **reading order** of all chapters of their novel (published, scheduled and drafts) from the novel page: drag a chapter or use ↑ / ↓, then **Save order**.
- **Sort by chapter number** puts the list in number order in one click (`1, 1.1, 2, 3`); the writer can still adjust it, then saves.
- The saved order is what readers get: the chapter list, Contents and previous / next (req_006). Changing a number alone does not move the chapter until the order is sorted and saved.
- Reordering is blocked while a Mode 2 upload of that novel is still in preview (publish or cancel it first).

**Acceptance criteria**
- New chapters get the next run number by default; the writer can set e.g. `1.1`; invalid or duplicate numbers are rejected by the backend.
- Sort by chapter number + Save puts `1.1` between `1` and `2` for readers, including previous / next.
- Only the owner can reorder or renumber (enforced by the backend).

---

## 6. Open Questions & Suggestions

### Clarifications needed
None open.

### Suggested changes
None open.

### Technical implications (new dependencies — need approval per `CLAUDE.md`)
- Django REST Framework — API layer (req_014).
- Google OAuth 2.0 library, e.g. `django-allauth` with the Google provider (req_002). Needs a Google Cloud OAuth client ID / secret in `.env`.
- Background job runner for scheduled publishing, ranking recalculation and ban expiry, e.g. Celery + Redis or a periodic task (req_022, req_008, req_013).
- `pythainlp` 5.4.1 — Thai word segmentation for search (req_015).
- `python-docx` for `.docx` file upload (req_005).
- Media storage for images (local volume first, object storage later) and `Pillow` for image validation (req_010, req_011).
- HTML sanitization for chapter content, e.g. `nh3` (req_004, req_005).
