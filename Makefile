.PHONY: verify lint typecheck guard test build audit claims \
        backend-install backend-lint backend-typecheck backend-test backend-verify backend-run backend-migrate

verify: lint typecheck guard test build audit backend-verify

lint:
	npm run lint

typecheck:
	npm run typecheck

guard:
	npm run guard

claims:
	node tests/claims/run-claims.mjs

test:
	npm test

build:
	npm run build

audit:
	npm audit --omit=dev

# ── Backend Targets ──────────────────────────────────────────────────────────

backend-install:
	cd backend && uv sync --extra dev

backend-lint:
	cd backend && uv run ruff check .

backend-typecheck:
	cd backend && uv run mypy app/

backend-test:
	cd backend && uv run pytest tests/unit/ -v --no-header --no-cov -p no:warnings

backend-openapi:
	cd backend && python scripts/export_openapi.py

backend-verify: backend-lint backend-typecheck backend-test backend-openapi

backend-run:
	cd backend && uv run uvicorn app.main:app --reload

backend-migrate:
	cd backend && uv run alembic upgrade head
