# VibeStudyAI developer commands.
# Works with a virtual environment at .venv if present, otherwise system python3.

SHELL := /bin/bash

PY := $(shell if [ -x "$(CURDIR)/.venv/bin/python" ]; then echo "$(CURDIR)/.venv/bin/python"; else echo python3; fi)
NPM := npm

.PHONY: help dev api worker beat frontend install migrate test lint eval seed build check health gateway-check clean

help:
	@echo "VibeStudyAI targets:"
	@echo "  make dev      Start API, Celery worker, Celery beat and Vite dev server"
	@echo "  make test     Run backend (pytest) and frontend (vitest) tests"
	@echo "  make lint     Run ruff on the backend"
	@echo "  make check    Dependency wheel check + sqlite-vec/FTS5 check"
	@echo "  make gateway-check  Day 4 AI gateway gate (tier streaming + key failover)"
	@echo "  make migrate  Apply Django migrations"
	@echo "  make health   Query /api/v1/health/"
	@echo "  make build    Build the frontend production bundle"
	@echo "  make install  Install backend and frontend dependencies"
	@echo "  make eval     Evaluation harness (placeholder until day 14)"
	@echo "  make seed     Seed database (placeholder until day 13)"

install:
	$(PY) -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
	cd frontend && $(NPM) install

migrate:
	@mkdir -p backend/staticfiles backend/media
	cd backend && $(PY) manage.py migrate --noinput

api:
	@mkdir -p backend/staticfiles backend/media
	cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m uvicorn config.asgi:application --host 0.0.0.0 --port 8000 --reload

worker:
	cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m celery -A config worker -l info

beat:
	cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m celery -A config beat -l info

frontend:
	cd frontend && $(NPM) run dev

dev:
	@mkdir -p backend/staticfiles backend/media
	@echo "Starting VibeStudyAI dev stack: API, worker, beat, frontend..."
	@set -e; \
	PIDS=""; \
	trap 'echo; echo "Stopping dev stack..."; kill $$PIDS 2>/dev/null || true' INT TERM EXIT; \
	(cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m uvicorn config.asgi:application --host 0.0.0.0 --port 8000 --reload) & PIDS="$$PIDS $$!"; \
	(cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m celery -A config worker -l info) & PIDS="$$PIDS $$!"; \
	(cd backend && APP_ENV=$${APP_ENV:-local} $(PY) -m celery -A config beat -l info) & PIDS="$$PIDS $$!"; \
	(cd frontend && $(NPM) run dev) & PIDS="$$PIDS $$!"; \
	wait

test:
	cd backend && $(PY) -m pytest
	cd frontend && $(NPM) test

lint:
	cd backend && $(PY) -m ruff check .

check:
	$(PY) backend/scripts/check_deps.py

gateway-check:
	$(PY) backend/scripts/ai_gateway_check.py

health:
	$(PY) -c "import json, urllib.request; print(json.dumps(json.load(urllib.request.urlopen('http://localhost:8000/api/v1/health/')), indent=2))"

build:
	cd frontend && $(NPM) run build

eval:
	@echo "Evaluation harness arrives on Day 14 (see PLAN.md)."

seed:
	@echo "Database seeding arrives on Day 13 (see PLAN.md)."

clean:
	rm -rf backend/staticfiles backend/media backend/db.sqlite3 backend/celerydb.sqlite* frontend/dist
	find backend -type d -name __pycache__ -prune -exec rm -rf {} +
