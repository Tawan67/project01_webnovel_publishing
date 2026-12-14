# CLAUDE.md — project-01-webnovel-translate-public

SpiralNovel: a web app for translating and publishing web novels. Backend: Django + PostgreSQL. Frontend: React (Vite). Everything runs via Docker Compose.

This file holds the project's context and rules. Read it before starting any task.

### Project docs (source of truth)
| File | Content |
|---|---|
| `PRD.md` | Requirements `req_001`–`req_032` with acceptance criteria |
| `ROADMAP.md` | 5 phases; which reqs go in which phase |
| `API_SPEC.md` | Every endpoint: method, path, request body, response JSON, error codes |
| `DB_DIAGRAM.md` | Models, relationships, constraints (Mermaid) |
| `TEST_CASES.md` | Test cases `TC-<req>-<nn>` for every requirement |
| `DESIGN.md` | Look and feel (SpiralNovel brand): token values for both themes, fonts, icons, component styles, motion. Behaviour stays in the docs above; they win if they disagree |

- When behavior changes, update the matching doc **in the same change**. If code and docs disagree, ask which is right — don't guess.

---

## 1. Tech Stack

### Backend (`backend/`)
| Part | Version | Notes |
|---|---|---|
| Python | 3.12 (`python:3.12-slim`) | |
| Django | 6.1.4 | project = `config`, main app = `api` |
| PostgreSQL | 17 (`postgres:17`) | connected via `psycopg` 3.3.9 (+ `psycopg-binary`) |
| Gunicorn | 27.0.1 | WSGI server in the container (port 8000) |
| Django REST Framework | 3.18.3 | API layer under `/api/v1/` |
| Redis client | redis 8.2.0 | Django `RedisCache` for rate limits / admin lockout when `REDIS_URL` is set |
| django-allauth | 65.23.1 | Google sign-in only (req_002); pulls in requests, oauthlib, PyJWT, cryptography (all pinned) |
| nh3 | 0.3.8 | sanitises chapter HTML (`chapters/sanitize.py`); preview and storage use the same function |
| Pillow | 13.0.0 | checks and re-encodes uploaded covers / chapter images to WebP (`api/images.py`) |
| pythainlp | 5.4.1 | Thai word segmentation for title search (`novels/search.py`, engine `newmm`, bundled dictionary, no network); `Novel.title_tokens` + GIN index (needs `django.contrib.postgres`) |
| python-docx | 1.2.0 | reads `.docx` chapter files in Mode 2 (`chapters/importing.py`); pulls in lxml 6.2.1, typing_extensions 4.16.0 |
| Others | asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6 | |

- **All endpoints are DRF views under `/api/v1/`** (req_014).
- Shared API behaviour lives in `api/`: error format (`api/exceptions.py` — raise an `APIError` subclass for the codes in `API_SPEC.md`), pagination (`api/pagination.py`), session auth that returns 401 to guests (`api/authentication.py`), shared permissions `IsWriter` / `IsOwner` / `IsAdmin` that raise `WRITER_ROLE_REQUIRED` / `NOT_OWNER` / `ADMIN_REQUIRED` (`api/permissions.py`). The session auth class also ends the session of a site-banned user (403 `ACCOUNT_BANNED`).
- Bans (req_013): anything that opens or changes a novel calls `moderation.services.check_novel_access(user, novel)` (403 `NOVEL_BANNED_FOR_USER`), and public queries hide site-banned users' content via `novels.services.visible_novels()` / `site_banned_user_ids()`.
- **Background jobs** (no Celery): a job is a plain function in `<app>/jobs.py` with `@job(every=timedelta(...))` from `api/jobs.py`; one-off work uses `enqueue(name, **kwargs)` (runs after commit). Jobs must be idempotent, take JSON-serialisable arguments only and never depend on a request; correctness must not wait for a job (it only cleans up or precomputes). `api/jobs.py` is the only module that knows how jobs run — moving to Celery later means changing only that file, `requirements.txt`, a new `config/celery.py` and the `scheduler` service. Run due jobs once with `python manage.py run_jobs`.
- Apps read each other's data through a `services.py` module (e.g. `chapters/services.py: published_chapters(novel)`), not through each other's models / views.
- DRF defaults (`settings.REST_FRAMEWORK`): session auth + CSRF, **`IsAuthenticated` unless a view sets `permission_classes`**, JSON only.
- Custom user model `accounts.User` (`AUTH_USER_MODEL`); always reference it via `settings.AUTH_USER_MODEL` / `get_user_model()`.
- Uploaded files live in `MEDIA_ROOT` (`DJANGO_MEDIA_ROOT`, default `backend/media/`, git-ignored) and are served at `/media/` by nginx only — Django never serves them. Every image upload goes through `api/images.py` (`open_image` checks size and real type, then re-encode with `to_webp`); never store an uploaded file as it came.
- To add any new library, ask first, then add it to `requirements.txt` with a pinned version (`==`).
- `requirements.txt` must stay UTF-8 (on Windows PowerShell, use `pip freeze | Out-File -Encoding utf8 requirements.txt`, not `>`).
- Config is read from environment variables (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `POSTGRES_*`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `DJANGO_SECURE_HTTPS`, optional `DJANGO_THROTTLE_ANON`). With `DJANGO_DEBUG` off, the app refuses to start without `DJANGO_SECRET_KEY` or with `*` in `DJANGO_ALLOWED_HOSTS`. Set `DJANGO_SECURE_HTTPS=1` only in production behind HTTPS: it turns on Secure cookies and HSTS, and trusts `X-Forwarded-Proto`.
- Google sign-in: only allauth's Google login + callback URLs are mounted (`accounts/urls.py`) — never `include("allauth.urls")` (it would add password login / sign-up pages). Custom behaviour is in `accounts/adapters.py`.
- `TIME_ZONE = 'UTC'`, `LANGUAGE_CODE = 'en-us'`.

### Frontend (`frontend/`)
| Part | Version | Notes |
|---|---|---|
| React / React DOM | ^19.3.1 | |
| Router | `react-router` ^8.5.3 | `BrowserRouter` in `main.jsx`; routes in `App.jsx` |
| Vite | ^8.4.0 | + `@vitejs/plugin-react` ^6.3.0 |
| Language | JavaScript (JSX) | **Not TypeScript** (`@types/react` is only there for editor support) |
| Linter | oxlint ^1.94.0 | config in `.oxlintrc.json` (plugins: react, oxc) |
| Unit tests | Vitest ^5.1.2 + Testing Library (`@testing-library/react` ^16.3.3, `jest-dom` ^6.9.1) + jsdom ^31.0.1 | config in `vite.config.js` (`test` block), setup in `src/test/setup.js` |
| Styling | Tailwind CSS 4.3.5 (`tailwindcss` + `@tailwindcss/vite`) | utility classes in JSX; `src/index.css` holds `@import "tailwindcss";` and the theme (`@theme`). **No other CSS framework / CSS-in-JS** |
| Node (build) | 22 (`node:22-alpine`) | |
| Web server (prod) | nginx:alpine | serves `dist/` and proxies `/api/` → `backend:8000` with `Host $http_host` (keeps the port; needed for CSRF and the Google redirect URI) |

- Not Next.js — a plain Vite SPA. Pages: `/`, `/signin`, `/dashboard`, `/novels` (browse with tag / type / status filters in the URL), `/search` (title search + tag filter, `?q=&tags=`; search box in the header, an icon on mobile), `/novels/new`, `/novels/:id`, `/novels/:id/edit`, `/novels/:id/chapters/new`, `/novels/:id/chapters/upload` (Mode 2), `/chapters/:id`, `/chapters/:id/edit`, `/profile` (avatar at the top right of the header: display name, role switch, sign out; links to `/likes`), `/likes` (liked novels, req_021), `/writers/:id` (writer info page, req_016; linked from the Writer field on novel pages), `/admin` (admins only: reports (req_024, default tab), users, bans, banned content with Unban, tags; admin Ban / Delete buttons also live on the novel and chapter pages; readers report content with `ReportButton`).
- The signed-in user comes from `useAuth()` (`AuthProvider` loads `/me/` once; `me` is `null` for guests). API calls go through `services/api.js` (`apiFetch` adds the CSRF header and throws `ApiError` with `code` / `details`; pass a `FormData` as `body` for file uploads).
- In the Mode 1 editor an image is a paragraph of its own written as `[image: /media/chapters/<name>.webp]` (`utils/chapterText.js`); the "Insert image" button (`components/ImagePicker.jsx`) uploads it and adds that line.
- Chapter HTML is rendered only by `components/ChapterContent.jsx` (preview and reader page share it, req_004). It is already sanitised by the backend; never render other user HTML with `dangerouslySetInnerHTML`.
- Static files the backend links to (e.g. the placeholder cover `/static/placeholder-cover.webp`) live in `frontend/public/`. Brand files (logo, favicons) live in `frontend/public/brand/`, made from the original artwork in the git-ignored `/logo/` folder (see `DESIGN.md` §4.1).
- SVG icons are components in `src/components/icons/` (`stroke="currentColor"`, `aria-hidden`), e.g. `DrillArrowIcon` for Next.
- In dev, Vite proxies `/api` → `http://localhost:8000`.

### E2E tests (`e2e/`)
| Part | Version | Notes |
|---|---|---|
| Playwright | `@playwright/test` ^1.65.2 | Chromium only; config in `e2e/playwright.config.js`; own `package.json` |

- Runs against the full stack from `docker compose up` (`http://localhost:8080`), timezone `Asia/Bangkok`. Override with `E2E_BASE_URL`.
- Google sign-in is mocked with the backend command `python manage.py e2e_login --email <x>@e2e.test --role WRITER` (prints a session key; only `@e2e.test` addresses are accepted; add `--admin` for an admin, e.g. `signIn(context, baseURL, { admin: true })`). Use `signIn()` / `api()` from `e2e/support/session.js`; they call it through `docker compose exec`.
- After the run, `globalTeardown` deletes every `@e2e.test` user, their novels and their uploaded files (`e2e_login --cleanup`). Set `E2E_KEEP_DATA=1` to keep them.

### Infrastructure
- `docker-compose.yml` has 5 services: `db` (with healthcheck), `redis` (`redis:8.12.1-alpine`, cache only, no persistence), `backend` (gets `REDIS_URL=redis://redis:6379/0` and `DJANGO_MEDIA_ROOT=/app/media`), `scheduler` (same image as backend, runs `python manage.py run_jobs --loop`: due background jobs every 60 s; no ports), `frontend`.
- Only `frontend` is exposed, at **http://localhost:8080** — the backend is reached only through nginx's `/api/` (so `/admin/` is not reachable from outside the compose network). nginx adds the SPA security headers (CSP etc.) in `frontend/nginx.conf`; keep the CSP in sync when the SPA needs a new origin (e.g. images, fonts).
- DB data lives in the `pgdata` volume; uploaded covers / chapter images in the `media` volume (backend writes it, nginx serves it read-only at `/media/` with a locked-down CSP). `/api/` accepts request bodies up to 110 MB (Mode 2 uploads).

---

## 2. Commands

### Docker (primary)
```bash
docker compose up --build          # build + run everything → http://localhost:8080
docker compose up -d               # run in the background
docker compose logs -f backend     # follow logs
docker compose down                # stop (DB data is kept)
docker compose down -v             # stop + delete DB volume  ⚠️ all data lost — ask first

# Django commands inside the container
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py set_admin --email <x>   # make a site admin (sign in with Google once first; --remove to undo)
docker compose exec backend python manage.py test
docker compose exec backend python manage.py shell
```
> The backend runs `migrate` automatically every time its container starts.

### Backend locally (without Docker)
```bash
cd backend
py -3.12 -m venv .venv            # Python 3.12, same as CI and the container (Windows: `py install 3.12` first)
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python manage.py runserver        # http://localhost:8000
python manage.py test             # run tests
```
- Requires a running PostgreSQL. To use the compose `db`, create a git-ignored `docker-compose.override.yml` that publishes it on the host only, e.g. `ports: ["127.0.0.1:15432:5432"]` under `services.db`, and run with `POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=15432` set in the shell (not in `.env`: the backend container reads `.env` and needs `POSTGRES_HOST=db`). Use `127.0.0.1`, not `localhost`: on Windows `localhost` tries IPv6 first and hangs.

### Frontend locally
```bash
cd frontend
npm install        # or npm ci
npm run dev        # dev server (HMR), proxies /api to localhost:8000
npm run lint       # oxlint
npm run build      # build to dist/
npm run preview    # preview the build
npm test           # Vitest, run once
npm run test:watch # Vitest, watch mode
```

### E2E tests (Playwright)
```bash
docker compose up -d --build      # start the stack first → http://localhost:8080
cd e2e
npm ci
npx playwright install chromium   # first time only (downloads the browser)
npm test                          # run all E2E tests
npm run test:ui                   # interactive UI mode
npm run report                    # open the last HTML report
```

### Run what CI runs (before pushing)
```bash
# backend (Postgres must be running)
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2

# frontend
cd frontend
npm ci && npm run lint && npm test && npm run build

# e2e (stack running via docker compose)
cd e2e
npm test
```

---

## 3. Coding Conventions

### General
- File names, variables, functions and commit messages in English.
- Make the smallest change that gets the job done; don't refactor unrelated code.
- Never hardcode secrets, passwords or production URLs — always read them from env.

### Backend (Python / Django)
- Follow PEP 8; use double quotes `"..."`.
- Business logic lives in apps (`api/` or a new app) — `config/` holds only settings / urls / wsgi / asgi.
- Each domain app has its own `urls.py`; `api/urls.py` includes them all, and `config/urls.py` mounts `api.urls` at `/api/v1/` (don't put app paths in `config/urls.py`).
- All endpoints start with `/api/v1/` (nginx proxies only `/api/`).
- After changing `models.py`, run `makemigrations` and commit the migration files every time.
- Never edit a migration that has already been committed — create a new one.
- Use the Django ORM; avoid raw SQL unless necessary.
- Structure:
  ```
  backend/
  ├── config/        # settings.py, urls.py, wsgi.py, asgi.py
  ├── api/           # shared API layer: urls.py (/api/v1/ root), exceptions.py, pagination.py, authentication.py, views.py (health)
  ├── accounts/      # User, auth, /me/          ┐
  ├── novels/        # Novel, Tag, RelatedLink   │ one app per domain (req_014):
  ├── chapters/      # Chapter, images, batches  │ models.py, urls.py, admin.py,
  ├── social/        # Like, Comment             │ tests/, migrations/
  ├── moderation/    # Ban, BlockedEmail, Report │
  ├── stats/         # reads, visits, rankings   ┘
  ├── manage.py
  └── requirements.txt
  ```

### Frontend (React / JS)
- **Function Components + Hooks only** — no Class Components.
- One component per file; file and component names in `PascalCase.jsx`.
- Hooks named `useXxx.js`; other files (utils, api) in `camelCase.js`.
- Always call the backend with a relative path `/api/...` (never hardcode `http://localhost:8000`).
- Code must pass `npm run lint` before the work counts as done (`react/rules-of-hooks` is an error).
- **Styling = Tailwind utility classes** in `className`. Rules:
  - No new `.css` files per component. The only CSS file is `src/index.css`: `@import "tailwindcss";`, design tokens in `@theme` (colours, fonts), and rare global base styles.
  - Repeated class groups → extract a component (e.g. `Button.jsx`), not `@apply`.
  - Use the shared pieces instead of repeating classes: `PageTitle` (page headings), `Panel` (white bordered box / list, `divided` for rows), `Button` / `buttonClasses()` (buttons, button-looking links), `linkClasses()` (text links), `NovelCard` (a novel in any list; pass extra content as children), `TagChip` (a tag, linking to `/novels?tags=<slug>`), `TagPicker` (pick tags from `GET /tags/`), `PageState` (loading / not found / error), `SignInPrompt`, `ErrorMessage`, `TextField`, `StickyActions` (button bar fixed to the bottom of the screen for previews / editors of long text), `DraftNotice`.
  - Pages where the writer types or uploads something not yet saved keep it in the tab with `utils/sessionDrafts.js` (sessionStorage; cleared on sign-out) and call `useUnsavedWarning(hasUnsavedWork)` for the browser's "Leave site?" question (req_004, req_005).
  - API calls from a button or form go through `useAction()` (`{ run, busy, error }`); data shown on a page loads with `useApi()`.
  - Look and feel (colour values, fonts, component styles) follow `DESIGN.md`. Until req_026 (Phase 5) the site has one theme, Abyss (dark).
  - Fonts are set once in `@theme` and self-hosted in `public/fonts/` (`@font-face` in `src/index.css`; CSP `font-src 'self'`, no font CDN): `--font-sans` (IBM Plex Sans Thai) for the whole site, `--font-display` (Prompt) for page titles / novel titles / site name, `--font-reading` (Noto Serif Thai) for chapter text (used only by `ChapterContent.jsx`).
  - Everything clickable shows a keyboard focus ring (`FOCUS_RING` from `buttonClasses.js`, already in `buttonClasses()` / `linkClasses()`) and is at least 40 px tall on touch (`min-h-10`).
  - **Colours = semantic tokens only** (defined in `@theme` in `src/index.css`, named by job): backgrounds `bg-canvas` / `bg-surface` / `bg-surface-muted` / `bg-surface-strong` / `bg-overlay/50`; text `text-fg` / `-soft` / `-body` / `-muted` / `-subtle`, `text-disabled`; lines `border-line-soft` / `border-line` / `border-line-strong`; brand `brand-50/100/600/700` + `text-on-brand`; accent `accent-500` (decoration / active state, not body text); `sheen` (primary-button shine only); status `danger-*`, `warning-*`, `info-*`, `success-*` (only the shades defined there). Never use Tailwind palette colours (`slate-*`, `red-*`, `white`, …) in JSX or `index.html` — TC-G-05 (`src/designTokens.test.js`) fails. Need a new colour? Add a token to `@theme` first. Shadows: `shadow-card`, `shadow-bar`, `shadow-glow` (no `shadow-[…]` with raw colours). Text / background pairs must pass WCAG AA — TC-G-06 checks the values in `index.css`.
  - No `<style>` tags or `style="..."` HTML (e.g. in chapter content): the nginx CSP (`style-src 'self'`) blocks them in production. Avoid React `style={...}` too (it is not blocked, but keep styling in Tailwind); allowed only for truly dynamic values such as a computed width.
  - **Responsive is required** (req_030): every page must work from 360 px mobile to desktop with no horizontal scrolling. Build mobile-first (base classes = mobile, then `sm:` / `md:` / `lg:` for wider screens). Long text / URLs must wrap (the layout root has `wrap-anywhere`, so they do by default; don't undo it with `whitespace-nowrap` on user text), wide content (tables, admin lists) scrolls inside its own `overflow-x-auto` box, nav and button rows wrap or stack on small screens, and tap targets stay usable on touch (no hover-only actions). A new page goes into the page list of `e2e/tests/responsive.spec.js` (TC-030-01) in the same change.
  - Dark mode (req_026, Phase 5) = a second set of token values in `src/index.css` (e.g. under `[data-theme="dark"]`); components need no `dark:` classes.
  - Tests never query by Tailwind class names (use role / label, see Testing).
- Folder structure to use as the project grows:
  ```
  frontend/src/
  ├── components/    # reusable UI
  ├── pages/         # full pages (once a router is added)
  ├── hooks/         # custom hooks
  ├── services/      # functions that call /api
  ├── assets/
  ├── App.jsx
  └── main.jsx
  ```
- If the project later moves to TypeScript: no `any` (use `unknown` + type guards instead).

### Security (req_028, OWASP Top 10:2025)
- Every new **write endpoint** goes into `ACCESS_MATRIX` in `api/tests/test_security_access.py` (TC-028-01 fails otherwise), with guest 401 / wrong role 403 / not owner 403 tests.
- Use the ORM only. `.raw()`, `.extra()`, `cursor()` and `RawSQL()` are blocked by TC-028-09; any exception needs a security review first.
- Make server-owned fields read-only in serializers. Validate user URLs as `http` / `https` **in the serializer**: DRF drops model `URLValidator`s.
- Write endpoints open to guests on purpose (only `POST /stats/visit/` so far) go into `PUBLIC_WRITES` in `api/tests/test_security_access.py` with a reason, instead of `ACCESS_MATRIX`.
- Guests are told apart only by the `anon_id` cookie (`stats/visitors.py`: `anon_id(request)` + `AnonymousIdMiddleware`); never use the IP address or the session for read / visit counting.
- Log security events with `api.security.log_security_event(event, request, **fields)`. Log user ids, never emails, tokens or cookies. 401 / 403 / 429 are already logged by the exception handler.
- Rate limits live in `settings.REST_FRAMEWORK` (`api/throttling.py` uses the `X-Real-IP` that nginx sets). Exempt an endpoint only with a reason (`throttle_classes = []`, like `/health/`). Writes other people see get a stricter per-user limit: set `write_throttle_scope = "<rate>"` on the view and add the rate (e.g. `comment`, `like`); GET requests are never counted.
- Cache: Redis when `REDIS_URL` is set (docker compose), otherwise per-process memory. In tests the cache is a dummy one, so throttling and the admin lockout are off; their tests switch on `LocMemCache` (and patch `SimpleRateThrottle.THROTTLE_RATES` for throttling). If rate limits get in the way of local / E2E testing, set `DJANGO_THROTTLE_ANON` (e.g. `1000/min`, format `<n>/<sec|min|hour|day>`) in `.env` for that stack only (CI's throwaway `.env` does) — never in production, and don't remove the limits.
- The Django admin login locks an IP out after 5 failed passwords for 15 minutes (`accounts/lockout.py`, `accounts.admin_apps.SecureAdminConfig` replaces `django.contrib.admin`).
- CI runs `pip-audit` (backend) and `npm audit` (frontend, e2e) and fails on any known vulnerability (TC-028-16).

---

## 4. Workflow / Rules

1. **Always plan before changing code** — state which files will change and how, then wait for confirmation before starting (except for typos / very small fixes).
2. **Never edit `.env`** and never print its values — if a new variable is needed, give its name and let the project owner add it.
3. Don't commit, push or create branches unless asked. When asked, work on a feature branch (`feature/<short-name>`, `fix/<short-name>`) and merge into `master` through a pull request — never push straight to `master`.
4. Don't add, remove or upgrade dependencies (pip / npm) without asking first.
5. Don't run commands that delete data (`docker compose down -v`, `flush`, deleting migrations, `DROP`) without asking first.
6. Don't change `docker-compose.yml`, `Dockerfile`, `nginx.conf` or `.github/workflows/ci.yml` without explaining why first.
7. Don't touch `node_modules/`, `.venv/`, `dist/`, `__pycache__/`, `e2e/test-results/`, `e2e/playwright-report/`.
8. After making changes, verify:
   - Backend: `python manage.py test` passes; migrations exist if models changed.
   - Frontend: `npm run lint` passes; `npm run build` passes.
   - The test cases in `TEST_CASES.md` for the reqs you touched are implemented and pass.
9. Never delete, skip or weaken a failing test to make CI green — fix the code, or ask if the test itself looks wrong.
10. End with a short summary: which files changed, what was tested, and anything left open.

---

## 5. Testing

### Where tests live
- Each Django app has a `tests/` package: `<app>/tests/test_<topic>.py` (e.g. `novels/tests/test_tags.py`). Delete the default `tests.py` when creating `tests/`.
- Tests for shared API behaviour use test-only views in `api/tests/views.py` + `api/tests/urls.py` via `@override_settings(ROOT_URLCONF="api.tests.urls")`.
- Shared helpers (create user / writer / admin / novel / chapter) in `<app>/tests/factories.py` (users: `accounts/tests/factories.py`, novels / tags: `novels/tests/factories.py`, chapters: `chapters/tests/factories.py`) — plain functions, no extra library unless approved.
- Frontend unit tests (Vitest): next to the file, `Component.test.jsx`. Use Testing Library queries by role / label (what the user sees), not CSS classes. Mock `fetch` to `/api/v1/...` — unit tests never hit the real backend: use `mockApi()` / `signedIn()` / `GUEST` from `src/test/mockApi.js`, `renderPage(path)` from `src/test/renderPage.jsx` and data from `src/test/fixtures.js`. Interactions use `fireEvent` (no `user-event` installed).
- E2E tests (Playwright): `e2e/tests/<feature>.spec.js`. Test title starts with the TC id: `test("TC-010-05 chapter image never wider than the screen", ...)`. Use only test data the test itself creates (via the API), and mock Google sign-in.

### Linking tests to requirements
- Every test case in `TEST_CASES.md` has an id `TC-<req>-<nn>`; its test is named `test_tc_<req>_<nn>_<short_description>`:
  ```python
  def test_tc_020_05_tag_change_within_cooldown_returns_409(self):
      """TC-020-05: second tag change within 7 days is rejected."""
  ```
- New requirement or changed behavior → add / update the TCs in `TEST_CASES.md` **first**, then write the tests, then the code.
- A requirement is done only when all its TCs pass in CI.

### Rules for writing tests
- Use Django `TestCase` (each test in a rolled-back transaction) and DRF `APIClient` for API tests.
- Test against PostgreSQL (same as production) — never switch tests to SQLite.
- **Never call external services.** Mock Google OAuth (allauth callback / social login) in every auth test — use `accounts/tests/google.py` (`google_sign_in()`, `@fake_google_app`).
- **Time-dependent logic** (schedules, cooldowns, ban expiry, 24 h read de-duplication, 30-day windows): patch `django.utils.timezone.now` to a fixed time; never `sleep`. Check UTC ↔ UTC+7 conversions explicitly.
- **Files** (covers, images, `.docx`): build small files in memory with `api/tests/files.py` (`image_file`, `docx_file`, `txt_file`, `oversized_file`) and use `@override_settings(MEDIA_ROOT=temp_media_root().name)` so nothing is written to the real media folder. E2E tests build PNG / `.docx` files with `e2e/support/files.js` (Node's zlib only).
- **Permissions:** for every write endpoint, test guest (401), wrong role / not owner (403) and the allowed user.
- **Errors:** assert the error `code` from `API_SPEC.md`, not only the HTTP status.
- One behavior per test; arrange → act → assert; no test depends on another test's data.

---

## 6. CI (GitHub Actions)

- Workflow: `.github/workflows/ci.yml`. Runs on every push to `master` and every pull request.
- Jobs:
  | Job | Steps |
  |---|---|
  | `backend` | Python 3.12 + Postgres 17 service → `pip install` → `pip-audit` → `manage.py check` → `makemigrations --check --dry-run` → `manage.py test` |
  | `frontend` | Node 22 → `npm ci` → `npm audit` → `npm run lint` → no hardcoded `localhost:8000` in `src/` → `npm test` (Vitest) → `npm run build` |
  | `e2e` | After the other two pass: writes a throwaway `.env` → `docker compose up -d --build` → waits for `/api/v1/health/` → `npm ci` + `npm audit` → Playwright (Chromium). On failure: uploads the Playwright report and prints Docker logs |
- CI uses its own throwaway env values (`DJANGO_SECRET_KEY=ci-insecure-secret`, DB `appdb` / `appuser`); the `e2e` job writes them to a temporary `.env` inside the CI runner. The real `.env` is never committed, and real secrets never go in the workflow file — use GitHub Secrets if a job ever needs one.
- A red CI blocks merging to `master` (once branch protection is on). Fix the cause; don't disable steps.
- When new tools are approved, add them to CI in the same change, e.g.:
  - Coverage → `coverage run manage.py test` + `coverage report --fail-under=80` (target once Phase 1 is done).
- Changing `ci.yml` follows the same rule as Docker files: explain why first.

---

## 7. Notes
- `DEBUG` is enabled only with `DJANGO_DEBUG=1` (off by default).
