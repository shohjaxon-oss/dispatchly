# YOLBARS API — Backend

FastAPI backend for the YOLBARS Dispatch Platform.

## Stack

- **Python 3.12** · FastAPI · Pydantic v2 · SQLAlchemy 2.0 (async) · Alembic · arq · Redis
- **PostgreSQL 16** with RLS tenant isolation
- **Docker Compose** for local development

## Quick Start

```bash
# 1. Copy env template
cp .env.example .env
# (edit .env — set real secrets before running in production)

# 2. Install dependencies
uv sync --extra dev

# 3. Start infrastructure
docker compose up -d postgres redis mailpit minio

# 4. Run migrations
uv run alembic upgrade head

# 5. Start API server
uv run uvicorn app.main:app --reload
```

## Development

```bash
uv run pytest                # run all tests
uv run ruff check .          # lint
uv run mypy app/             # type check
```

## Architecture

See `docs/adr/` for Architecture Decision Records.
