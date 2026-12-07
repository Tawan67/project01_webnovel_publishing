# CLAUDE.md — project-01-webnovel-translate-public

A web app for translating and publishing web novels. Backend: Django + PostgreSQL. Frontend: React (Vite). Everything runs via Docker Compose.

This file holds the project's context and rules. Read it before starting any task.

---

## 1. Tech Stack

### Backend (`backend/`)
| Part | Version | Notes |
|---|---|---|
| Python | 3.12 (`python:3.12-slim`) | |
| Django | 6.1.4 | project = `config`, main app = `api` |
| PostgreSQL | 17 (`postgres:17`) | connected via `psycopg` 3.3.9 (+ `psycopg-binary`) |
| Gunicorn | 27.0.1 | WSGI server in the container (port 8000) |
| Others | asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6 | |

- **Django REST Framework is not installed yet.** The only API endpoint is `GET /api/health/` (plain `JsonResponse`).
- To add DRF or any new library, ask first, then add it to `requirements.txt` with a pinned version (`==`).
- `requirements.txt` must stay UTF-8 (on Windows PowerShell, use `pip freeze | Out-File -Encoding utf8 requirements.txt`, not `>`).
- Config is read from environment variables (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `POSTGRES_*`).
- `TIME_ZONE = 'UTC'`, `LANGUAGE_CODE = 'en-us'`.

### Frontend (`frontend/`)
| Part | Version | Notes |
|---|---|---|
| React / React DOM | ^19.3.1 | |
| Vite | ^8.4.0 | + `@vitejs/plugin-react` ^6.3.0 |
| Language | JavaScript (JSX) | **Not TypeScript** (`@types/react` is only there for editor support) |
| Linter | oxlint ^1.94.0 | config in `.oxlintrc.json` (plugins: react, oxc) |
| Styling | Plain CSS (`App.css`, `index.css`) | **No Tailwind** |
| Node (build) | 22 (`node:22-alpine`) | |
| Web server (prod) | nginx:alpine | serves `dist/` and proxies `/api/` → `backend:8000` |

- Not Next.js — a plain Vite SPA (no router yet).
- In dev, Vite proxies `/api` → `http://localhost:8000`.

### Infrastructure
- `docker-compose.yml` has 3 services: `db` (with healthcheck), `backend`, `frontend`.
- Only `frontend` is exposed, at **http://localhost:8080** — the backend is reached only through nginx's `/api/`.
- DB data lives in the `pgdata` volume.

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
docker compose exec backend python manage.py test
docker compose exec backend python manage.py shell
```
> The backend runs `migrate` automatically every time its container starts.

### Backend locally (without Docker)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python manage.py runserver        # http://localhost:8000
python manage.py test             # run tests
```
- Requires a running PostgreSQL and `POSTGRES_HOST=localhost` (the default `db` only works inside Docker).

### Frontend locally
```bash
cd frontend
npm install        # or npm ci
npm run dev        # dev server (HMR), proxies /api to localhost:8000
npm run lint       # oxlint
npm run build      # build to dist/
npm run preview    # preview the build
```
- No frontend test framework yet — ask before adding one (e.g. Vitest).

---

## 3. Coding Conventions

### General
- File names, variables, functions and commit messages in English.
- Make the smallest change that gets the job done; don't refactor unrelated code.
- Never hardcode secrets, passwords or production URLs — always read them from env.

### Backend (Python / Django)
- Follow PEP 8; use double quotes `"..."`.
- Business logic lives in apps (`api/` or a new app) — `config/` holds only settings / urls / wsgi / asgi.
- Put app URLs in `api/urls.py` and `include()` them from `config/urls.py` (don't put every path in `config/urls.py`).
- All endpoints start with `/api/` (nginx proxies only this path).
- After changing `models.py`, run `makemigrations` and commit the migration files every time.
- Never edit a migration that has already been committed — create a new one.
- Use the Django ORM; avoid raw SQL unless necessary.
- Structure:
  ```
  backend/
  ├── config/        # settings.py, urls.py, wsgi.py, asgi.py
  ├── api/           # models.py, views.py, urls.py, admin.py, tests.py, migrations/
  ├── manage.py
  └── requirements.txt
  ```

### Frontend (React / JS)
- **Function Components + Hooks only** — no Class Components.
- One component per file; file and component names in `PascalCase.jsx`.
- Hooks named `useXxx.js`; other files (utils, api) in `camelCase.js`.
- Always call the backend with a relative path `/api/...` (never hardcode `http://localhost:8000`).
- Code must pass `npm run lint` before the work counts as done (`react/rules-of-hooks` is an error).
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

---

## 4. Workflow / Rules

1. **Always plan before changing code** — state which files will change and how, then wait for confirmation before starting (except for typos / very small fixes).
2. **Never edit `.env`** and never print its values — if a new variable is needed, give its name and let the project owner add it.
3. Don't commit, push or create branches unless asked.
4. Don't add, remove or upgrade dependencies (pip / npm) without asking first.
5. Don't run commands that delete data (`docker compose down -v`, `flush`, deleting migrations, `DROP`) without asking first.
6. Don't change `docker-compose.yml`, `Dockerfile` or `nginx.conf` without explaining why first.
7. Don't touch `node_modules/`, `.venv/`, `dist/`, `__pycache__/`.
8. After making changes, verify:
   - Backend: `python manage.py test` passes; migrations exist if models changed.
   - Frontend: `npm run lint` passes; `npm run build` passes.
9. End with a short summary: which files changed, what was tested, and anything left open.

---

## 5. Notes
- `DEBUG` is enabled only with `DJANGO_DEBUG=1` (off by default).
- `frontend/src/App.jsx` is still the Vite starter template.
