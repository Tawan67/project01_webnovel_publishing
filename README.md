# SpiralNovel

A web novel publishing platform where writers publish original or translated novels chapter by chapter, and readers can browse, search, like, and comment on them. Admins moderate content, handle reports, manage bans, and view platform statistics.

## Development & Deployment Approach

- **Development, CI & Docker config (AI-assisted):** Application code, tests, documentation, GitHub Actions CI, `Dockerfile`s, and `docker-compose.yml` were generated with AI assistance.
- **Deployment & Hosting (Self-managed):** I handled deploying the stack to the internet on an **Ubuntu server** using **Docker**, and configuring the **custom domain** and access through **Tailscale**.

## Features

- **Authentication:** Google OAuth 2.0 sign-in only (no passwords).
- **Roles:** Single account with one-click switching between **Reader** and **Writer** roles, plus **Admin** moderation.
- **Publishing:**
  - Create and manage novels with cover images, tags, and content ratings.
  - Manual chapter editor with live preview and inline image uploads.
  - Batch chapter import from files (e.g., `.docx`).
  - Drafts, scheduled publishing, decimal chapter numbering, and 3-day soft-delete restore.
- **Reading & Social:** Chapter reader page (with Thai & Latin typography), likes, liked list, comments (edit/delete), and content reporting.
- **Search:** Title search with Thai word segmentation (`pythainlp`) and tag filtering.
- **Moderation & Admin:** Reports queue, user management, per-novel and site-wide bans, banned content review, tags management, and back-office statistics.
- **Security:** OWASP-focused baseline including HTML sanitization (`nh3`), WebP image re-encoding (`Pillow`), CSRF protection, session auth, rate limiting, and admin login lockout via Redis.

## Tech Stack

- **Backend:** Python 3.12, Django 6.1, Django REST Framework, Gunicorn, `django-allauth`, `pythainlp`, `nh3`, `Pillow`, `python-docx`
- **Frontend:** React 19, Vite 8, React Router, Tailwind CSS 4, `oxlint`, Vitest
- **Database & Cache:** PostgreSQL 17, Redis 8
- **Reverse Proxy / Static & Media:** Nginx (`nginx:alpine`)
- **Testing:** Django test suite, Vitest + Testing Library, Playwright E2E
- **Infrastructure:** Docker Compose (5 services: `db`, `redis`, `backend`, `scheduler`, `frontend`)

## Architecture

- **`frontend`** — Built React SPA served by Nginx; proxies `/api/` to `backend` and serves `/media/` read-only.
- **`backend`** — Django/DRF API served by Gunicorn; runs migrations automatically on startup.
- **`scheduler`** — Background job runner (`python manage.py run_jobs --loop`) sharing the backend image.
- **`db`** — PostgreSQL 17 with persistent volume (`pgdata`).
- **`redis`** — Ephemeral cache for rate limiting and admin login lockout.

## Project Documentation

- [`PRD.md`](./PRD.md) — Product requirements (`req_001`–`req_032`)
- [`ROADMAP.md`](./ROADMAP.md) — Development phases
- [`API_SPEC.md`](./API_SPEC.md) — REST API specification (`/api/v1/`)
- [`DB_DIAGRAM.md`](./DB_DIAGRAM.md) — Database schema (Mermaid)
- [`DESIGN.md`](./DESIGN.md) — Brand, themes, typography, and UI tokens
- [`TEST_CASES.md`](./TEST_CASES.md) — Test case reference

## CI Pipeline

GitHub Actions (`.github/workflows/ci.yml`) runs on pushes to `master` and pull requests:

1. **Backend:** `pip-audit`, `manage.py check`, migration check, and Django tests against PostgreSQL 17.
2. **Frontend:** `npm audit`, `oxlint`, hardcoded-URL check, Vitest unit tests, and production build.
3. **E2E:** Spins up the full Docker Compose stack and runs Playwright tests against it.

## Running Locally

1. Create a `.env` file with your PostgreSQL, Django, and Google OAuth variables:
   - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`
   - `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECURE_HTTPS`
   - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
2. Build and start the stack:
   ```bash
   docker compose up --build -d
   ```
3. Open `http://localhost:8080`.
4. (Optional) Promote an existing user to admin after they sign in once with Google:
   ```bash
   docker compose exec backend python manage.py set_admin --email <email>
   ```

## Self-Hosted Production Notes

- Deployed on an **Ubuntu server** using **Docker Compose**.
- Exposed to the internet via a **custom domain** connected with **Tailscale** (configure `DJANGO_ALLOWED_HOSTS` and `DJANGO_SECURE_HTTPS=1` behind HTTPS).
- Database (`pgdata`) and uploaded media (`media`) are persisted in Docker volumes.
