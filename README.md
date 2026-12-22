# VibeStudyAI

Personal Academic Intelligence & Autonomous Learning Platform — an AI-powered
academic workspace that understands a student's courses, materials, faculty
teaching styles, learning preferences and progress.

## Stack

- **Backend**: Django 5 + DRF, ASGI (uvicorn), Celery + beat, SQLite (local) /
  Postgres (deploy), sqlite-vec + FTS5 (local) / pgvector (deploy).
- **Frontend**: Vite + React + TypeScript + Tailwind CSS + shadcn/ui, PWA, EN/BN.
- **AI**: OpenRouter gateway with key pool, mock provider for tests.
- **Deploy**: Railway (Docker), optional Firebase Hosting for the frontend.

See `PLAN.md` for the full implementation plan and `srs.md` for requirements.

## Quick start (local)

```bash
# 1. Copy environment
cp .env.example .env

# 2. Create virtual env and install dependencies
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt -r backend/requirements-dev.txt
npm install --prefix frontend

# 3. Migrate and run everything (web, worker, beat, frontend)
make dev
```

Health check: <http://localhost:8000/api/v1/health/>

`make dev` works with or without a virtual environment — if `.venv/bin/python`
exists it is used, otherwise the system `python3` is used.

## Make targets

| Target        | Description                                              |
|---------------|----------------------------------------------------------|
| `make dev`    | Start API (uvicorn), Celery worker, beat and Vite dev server |
| `make test`   | Run backend tests (pytest) and frontend tests (vitest)   |
| `make lint`   | Run ruff on backend                                        |
| `make eval`   | Run evaluation harness (placeholder until day 14)         |
| `make seed`   | Seed database (placeholder until day 13)                  |
| `make build`  | Build frontend production bundle                          |
| `make migrate`| Apply Django migrations                                   |
| `make health` | Curl the health endpoint                                  |
| `make check`  | Dependency wheel check + sqlite-vec/FTS5 verification     |

## Repository layout

```
backend/   Django project (config/) and apps
frontend/  Vite + React + TS app
deploy/    Dockerfile, railway.toml, firebase.json (added day 29)
Makefile   dev | test | eval | seed | build
.env.example
```
