# Local Development Guide

## Prerequisites
- Docker Desktop (with Docker Compose v2)
- Python 3.12 + `uv` (`pip install uv`)
- Node.js 20+
- A Supabase project (free tier works) — or use the local Postgres service

## Quick Start

```bash
# 1. Copy environment file
cp .env.example .env
# Edit .env — fill in ANTHROPIC_API_KEY and SUPABASE_* values

# 2. Start all services
docker compose up -d

# 3. Wait for postgres to be healthy, then run migrations
make migrate

# 4. Open in browser
# API docs:  http://localhost:8000/docs
# Frontend:  http://localhost:3000
# Flower:    http://localhost:5555
# Grafana:   http://localhost:3001  (admin / value from GRAFANA_PASSWORD)
# Jaeger:    http://localhost:16686
```

## Supabase Setup (one-time)
1. Create a project at supabase.com
2. In SQL Editor, run `infra/supabase/migrations/0001_initial_schema.sql`
3. In Storage, create buckets: `artifacts` and `skill-packs`
4. Copy project URL + service role key + anon key into `.env`

## Running Tests
```bash
cd backend
uv sync --dev
uv run pytest tests/ -v
```

## Service Ports
| Service    | Port  |
|------------|-------|
| nginx      | 80    |
| API        | 8000  |
| Frontend   | 3000  |
| Sandbox    | 8080  |
| Postgres   | 5432  |
| Redis      | 6379  |
| Flower     | 5555  |
| Jaeger UI  | 16686 |
| Prometheus | 9090  |
| Grafana    | 3001  |

## Architecture Quick Reference
```
Browser → nginx:80 → /api/* → FastAPI:8000
                   → /*     → Next.js:3000

FastAPI → Celery worker (via Redis broker)
       → Sandbox container (HTTP on :8080)
       → Supabase (Auth + Postgres + Storage)
       → Redis (Pub/Sub for WebSocket events)

WebSocket: Browser ←→ FastAPI ←→ Redis Pub/Sub (live agent events)
```
