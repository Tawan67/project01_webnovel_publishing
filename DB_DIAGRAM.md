# DB / Class Diagram — SpiralNovel (Web Novel Publishing Platform)

Based on PRD v0.9. Grouped by Django app (req_014): accounts, novels, chapters, social, moderation, stats.
Classes marked `<<service>>` hold logic only and have no database table. `<<enumeration>>` classes become Django `TextChoices`.

```mermaid
classDiagram
direction LR

%% ========== accounts ==========
class User {
  +int id
  +str email
  +str display_name
  +str avatar_url
  +Role active_role
  +bool is_admin
  +Theme theme
  +bool age_confirmed
  +bool is_active
  +bool is_staff
  +datetime date_joined
  +switch_role(role) void
  +is_writer() bool
  +active_site_ban() Ban
  +can_read(novel) bool
  +can_write(novel) bool
}

class SocialAccount {
  +str provider
  +str uid
  +json extra_data
}

%% ========== novels ==========
class Novel {
  +int id
  +str title
  +list~str~ title_tokens
  +str synopsis
  +NovelType type
  +NovelStatus status
  +ContentRating rating
  +str author_name
  +str illustrator
  +ImageFile cover
  +str original_title
  +str original_language
  +str translator
  +ModerationState state
  +datetime deleted_at
  +datetime tags_changed_at
  +datetime last_published_at
  +int total_reads
  +int total_likes
  +datetime created_at
  +datetime updated_at
  +cover_url() str
  +is_visible_to(user) bool
  +can_change_tags() bool
  +next_tag_change_at() datetime
  +set_tags(tags) void
  +published_chapters() List~Chapter~
}

class Tag {
  +int id
  +str name
  +str slug
  +datetime created_at
}

class RelatedLink {
  +int id
  +str label
  +str url
}

%% ========== chapters ==========
class Chapter {
  +int id
  +str title
  +str content_html
  +int position
  +decimal number
  +ChapterStatus status
  +datetime publish_at
  +datetime published_at
  +ModerationState state
  +datetime deleted_at
  +str file_name
  +int upload_order
  +bool reviewed
  +datetime created_at
  +datetime updated_at
  +is_visible_to(user) bool
  +publish() void
  +previous() Chapter
  +next() Chapter
}

class ChapterImage {
  +int id
  +ImageFile image
  +int width
  +int height
  +int size_bytes
  +datetime uploaded_at
  +validate() void
}

class UploadBatch {
  +int id
  +BatchStatus status
  +SortMode sort_mode
  +ScheduleMode schedule_mode
  +datetime base_publish_at
  +int interval_value
  +IntervalUnit interval_unit
  +datetime created_at
  +add_files(files) List~Chapter~
  +reorder(chapter_ids) void
  +skip_review() void
  +confirm() void
  +validate_schedule() void
  +compute_publish_times() List~datetime~
}

%% ========== social ==========
class Like {
  +int id
  +datetime created_at
}

class Comment {
  +int id
  +str body
  +bool is_edited
  +bool is_deleted
  +datetime created_at
  +datetime updated_at
  +edit(body) void
  +soft_delete(by_user) void
}

%% ========== moderation ==========
class Ban {
  +int id
  +BanScope scope
  +str reason
  +datetime created_at
  +datetime expires_at
  +datetime lifted_at
  +is_active() bool
  +is_permanent() bool
  +lift(by_admin) void
}

class BlockedEmail {
  +str email
  +datetime expires_at
  +datetime created_at
}

class Report {
  +int id
  +ReportTarget target_type
  +int target_id
  +str reason
  +ReportStatus status
  +datetime created_at
  +datetime resolved_at
  +resolve(by_admin, status) void
}

%% ========== stats ==========
class ChapterRead {
  +int id
  +str anonymous_id
  +datetime read_at
}

class SiteVisit {
  +int id
  +str anonymous_id
  +date visit_date
  +datetime first_seen_at
}

class RecommendationEntry {
  +RecommendationGroup group
  +int rank
  +Novel novel
  +int score
  +bool in_window
  +datetime computed_at
}

%% ========== services (no table) ==========
class SearchService {
  <<service>>
  +tokenize(text) List~str~
  +search(query, tags) List~Novel~
}

class RecommendationService {
  <<service>>
  +recompute() void
  +home_recommendations(user) List~Novel~
}

class SchedulerService {
  <<service>>
  +publish_due_chapters() void
  +expire_bans() void
}

class StatsService {
  <<service>>
  +traffic(period) dict
  +user_counts() dict
}

%% ========== enums ==========
class Role {
  <<enumeration>>
  READER
  WRITER
}
class Theme {
  <<enumeration>>
  SYSTEM
  LIGHT
  DARK
}
class NovelType {
  <<enumeration>>
  ORIGINAL
  TRANSLATED
}
class NovelStatus {
  <<enumeration>>
  ONGOING
  COMPLETED
}
class ContentRating {
  <<enumeration>>
  GENERAL
  ADULT_18
}
class ModerationState {
  <<enumeration>>
  ACTIVE
  BANNED
  DELETED
}
class ChapterStatus {
  <<enumeration>>
  DRAFT
  SCHEDULED
  PUBLISHED
}
class BatchStatus {
  <<enumeration>>
  PREVIEW
  CONFIRMED
  CANCELLED
}
class SortMode {
  <<enumeration>>
  UPLOAD_ORDER
  ALPHABETICAL
  MANUAL
}
class ScheduleMode {
  <<enumeration>>
  NOW
  SAME_TIME
  FIXED_INTERVAL
}
class IntervalUnit {
  <<enumeration>>
  MINUTE
  HOUR
  DAY
}
class BanScope {
  <<enumeration>>
  NOVEL
  SITE
}
class ReportTarget {
  <<enumeration>>
  NOVEL
  CHAPTER
  COMMENT
}
class ReportStatus {
  <<enumeration>>
  OPEN
  RESOLVED
  DISMISSED
}
class RecommendationGroup {
  <<enumeration>>
  MOST_LIKED
  MOST_READ
}

%% ========== relationships ==========
User "1" -- "1" SocialAccount : signs in with Google
User "1" --> "0..*" Novel : owns
Novel "1" *-- "0..*" Chapter : contains
Novel "1" *-- "0..*" RelatedLink : has
Novel "0..*" --> "0..*" Tag : tagged with
User "1" --> "0..*" ChapterImage : uploads
Chapter "0..*" ..> "0..*" ChapterImage : shows by URL
User "1" --> "0..*" UploadBatch : creates
Novel "1" --> "0..*" UploadBatch : target
UploadBatch "0..1" o-- "1..*" Chapter : groups
User "1" --> "0..*" Like : gives
Novel "1" --> "0..*" Like : receives
User "1" --> "0..*" Comment : writes
Chapter "1" *-- "0..*" Comment : has
Chapter "1" --> "0..*" ChapterRead : counted in
User "0..1" --> "0..*" ChapterRead : reader
User "0..1" --> "0..*" SiteVisit : visitor
User "1" --> "0..*" Ban : banned user
User "1" --> "0..*" Ban : issued / lifted by admin
Novel "0..1" --> "0..*" Ban : scope NOVEL
User "1" ..> "0..1" BlockedEmail : by email, while a SITE ban is active
User "1" --> "0..*" Report : reporter
User "0..1" --> "0..*" Report : resolved by admin
Novel "1" --> "0..*" RecommendationEntry : ranked in

SearchService ..> Novel : uses
RecommendationService ..> Like : uses
RecommendationService ..> ChapterRead : uses
RecommendationService ..> RecommendationEntry : writes
SchedulerService ..> Chapter : publishes
SchedulerService ..> Ban : expires
StatsService ..> SiteVisit : uses
StatsService ..> User : uses
```

## Class → Requirement mapping

| Class | Django app | req_id |
|---|---|---|
| User, SocialAccount | accounts | 002, 003, 025, 026 |
| Novel, Tag, RelatedLink | novels | 001, 003, 007, 009, 011, 015, 020 |
| Chapter, ChapterImage | chapters | 004, 006, 009, 010, 022, 023, 032 |
| UploadBatch | chapters | 005, 022 |
| Like, Comment | social | 012, 018, 021 |
| Ban, BlockedEmail, Report | moderation | 013, 024 |
| ChapterRead, SiteVisit, RecommendationEntry | stats | 008, 019 |
| SearchService | novels | 015 |
| RecommendationService | stats | 008 |
| SchedulerService | chapters / moderation | 013, 022 |
| StatsService | stats | 019 |

## Constraints & indexes

| Table | Constraint / index |
|---|---|
| User | `email` unique |
| BlockedEmail | `email` unique |
| Tag | `name` unique, `slug` unique |
| Like | unique (`user`, `novel`) |
| Chapter | unique (`novel`, `position`); unique (`novel`, `number`) where `deleted_at` is null (req_032); `number` = decimal(7, 2), 0–99999.99; index (`status`, `publish_at`) for the scheduler |
| ChapterRead | index (`chapter`, `user`, `read_at`) and (`chapter`, `anonymous_id`, `read_at`) for 24 h de-duplication; index (`read_at`) for 30-day windows |
| SiteVisit | unique (`anonymous_id`, `visit_date`) |
| Ban | index (`user`, `scope`, `lifted_at`, `expires_at`) |
| Report | unique (`reporter`, `target_type`, `target_id`) where `status = OPEN`; index (`status`, `created_at`) |
| Novel | index (`state`, `last_published_at`) for Home; GIN index on `title_tokens` for search |

## Design notes

- **Times:** every `datetime` is stored in UTC; the frontend converts to/from UTC+7.
- **User** is the custom user model `accounts.User` (`AUTH_USER_MODEL`), built on Django's `AbstractBaseUser` + `PermissionsMixin`, so it also has `password`, `last_login`, `is_superuser`, `groups` and `user_permissions`. `email` is the username. Google users get an unusable password; `password` and `is_staff` are only for the Django admin site (`createsuperuser`), separate from the app's `is_admin`.
- **Foreign keys:** `Novel.writer` → User (the owner, `PROTECT`), `RelatedLink.novel`, `Chapter.novel` (`CASCADE`, but novels are only soft-deleted). `ModerationState` lives in `novels.models` and is shared with `chapters`.
- **RelatedLink.url** accepts only `http` / `https` (req_028, A01); the same rule is enforced in the API serializer.
- **Novel.cover** (Phase 2, req_011) is a WebP file cropped to 2:3 (at most 600 × 900) under `media/covers/`, with a new file name on every upload; `cover_url()` returns the placeholder when it is empty. **Novel.title_tokens** comes with search (Phase 4).
- **ChapterImage** (req_010) belongs to the user who uploaded it (`uploader`, CASCADE), because images are uploaded before the chapter is saved. Chapters show it by its URL (`/media/chapters/<random>.webp`) in `content_html`; there is no foreign key from Chapter. Every upload is re-encoded to WebP (metadata removed).
- **User.active_role** is READER or WRITER (switchable from Home). Admin is a separate flag `is_admin`, so it cannot be switched on by the user.
- **SocialAccount** comes from django-allauth (Google provider); no password field. allauth also adds `EmailAddress`, `SocialApp` and `SocialToken` tables (unused: the Google app is configured from env, tokens are not stored).
- **Like** is unique per (user, novel).
- **Comment** is plain text (max 2000 characters), soft-deleted (`is_deleted`) so admins can still review reported comments; `is_edited` is set by `edit()` (req_018). Comments and likes are deleted with their user, chapter or novel (CASCADE).
- **Novel visibility:** hidden when `state != ACTIVE`, when the owner has an active SITE ban, or when the viewer has an active NOVEL ban for it.
- **Ban.expires_at = null** means permanent. A ban is active while `lifted_at` is null and `expires_at` is null or in the future (`Ban.objects.active()`), so it ends on time without any job. `lifted_at` / `lifted_by` record an early lift by an admin. `created_by` / `lifted_by` are SET_NULL; `novel` must be set exactly when `scope = NOVEL` (check constraint).
- **BlockedEmail** (lower-case email) keeps `expires_at` = end of the user's longest active SITE ban (null = permanent); it is updated when a SITE ban is created or lifted, and also ends on time by itself. The `expire_bans` job (`moderation/jobs.py`, every minute) only deletes expired rows.
- **Tag cooldown:** `Novel.tags_changed_at` + 7 days = `next_tag_change_at()`. Tags chosen when the novel is created do not start the cooldown. Only admins create or delete `Tag`.
- **Search:** `Novel.title_tokens` is filled by PyThaiNLP when the novel is saved.
- **ChapterRead:** at most one row per viewer per chapter per 24 h, only for PUBLISHED chapters. A viewer is `User` (then `anonymous_id` is empty), or `anonymous_id` (the `anon_id` cookie) for guests. `Novel.total_reads` and `total_likes` are cached counters, changed in the same transaction as the ChapterRead / Like row.
- **SiteVisit:** `visit_date` is the day in UTC+7; `user` is filled when the visitor is signed in. ChapterRead / SiteVisit keep their rows when the user is deleted (`user` SET_NULL).
- **RecommendationEntry** is a snapshot rebuilt every hour (`stats.jobs.recompute_recommendations`): up to 30 ranked candidates per group (unique `group` + `rank`), so Home can still show 5 MOST_LIKED, then 5 MOST_READ excluding those, after skipping novels hidden since the snapshot or 18+ for the viewer. Rolling 30-day window; `in_window = false` marks the all-time fill.
- **UploadBatch (Mode 2):** fields `novel`, `created_by`, `status`, `sort_mode`, `schedule_mode`, `created_at` (Phase 2); `base_publish_at`, `interval_value`, `interval_unit` come with scheduling (Phase 5). `Chapter.batch` (SET_NULL), `file_name`, `upload_order` and `reviewed` are filled only for Mode 2 chapters. Chapters get positions when uploaded; reordering swaps positions within the batch. Cancelling deletes the batch's drafts and sets `CANCELLED`. Chapters stay DRAFT until `confirm()`. FIXED_INTERVAL allows max 7 chapters, one unit only, interval 1 to 2 days / 48 h / 2880 min. The +3-day limit applies to `base_publish_at` only.
- **Chapter (Mode 1)** uses `publish_at` directly without an UploadBatch.
- **Delete & restore (req_029):** `Novel` / `Chapter` get `deleted_at` and `deleted_by` (User, SET_NULL) when `state` becomes DELETED. The owner can restore (back to ACTIVE, both fields cleared) while `deleted_by` is the owner and less than 72 h have passed (`RESTORE_WINDOW`); admin deletions are not restorable. Rows are never purged.
- **Report** points to its target by `target_type` + `target_id` (no foreign key, so a report outlives its target). `reporter` → User (CASCADE), `resolved_by` → User (SET_NULL). Only one OPEN report per reporter per target; once resolved / dismissed the user can report it again (req_024).
- **18+ confirmation:** stored on `User.age_confirmed` for signed-in users, and in the browser for guests.
