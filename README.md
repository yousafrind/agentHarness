# Agent Runtime

A general-purpose AI agent platform that turns natural language prompts into executable task graphs — with sandboxed code execution, persistent memory, skill packs, and a live-streaming frontend.

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)

---

## Overview

Agent Runtime decomposes a user's prompt into a directed acyclic task graph (DAG), executes each node using the right tool (Python, Node.js, shell, browser, or external API), observes the result, and refines until the goal is achieved — all inside an isolated sandbox.

```
Prompt → Planner → Task Graph → Executor → Sandbox → Artifacts
                        ↑                      ↓
                    Refine  ←←←  Observe  ←←←←←
```

---

## Features

| Category | Details |
|---|---|
| **Agent Loop** | Plan → Execute → Observe → Refine (up to 3 refinement cycles) |
| **Planner** | LLM generates a validated DAG; cycle detection via `graphlib` |
| **Sandbox** | [agent-infra/sandbox](https://github.com/agent-infra/sandbox) — isolated Chromium + Python + Node per run |
| **Tools** | `python_exec`, `node_exec`, `shell_exec`, `filesystem`, `browser`, `external_api` |
| **Memory** | Short-term (Redis), long-term (Postgres), semantic (pgvector cosine search) |
| **Skill Packs** | LLM-generated domain knowledge packs injected into prompts |
| **Multi-model** | Claude Sonnet 4.6, Claude Haiku 4.5, GPT-4o Mini (via LiteLLM) |
| **SaaS-ready** | Multi-tenant, row-level security, quota gating, billing hooks |
| **Observability** | structlog + OpenTelemetry → Jaeger, Prometheus + Grafana, LLM cost tracking |
| **Real-time UI** | WebSocket event stream, React Flow DAG visualiser, live task log |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         nginx :80                           │
│          /api/* → FastAPI :8000   /* → Next.js :3000        │
└───────────────────────┬─────────────────────────────────────┘
                        │
          ┌─────────────▼─────────────┐
          │      FastAPI (API)         │
          │  REST + WebSocket /ws/*    │
          └─────┬──────────┬──────────┘
                │          │
        Celery  │      Redis Pub/Sub
        (Redis) │      (live events)
                │
    ┌───────────▼───────────┐
    │     Celery Worker      │
    │   AgentLoop.run()      │
    │  Plan→Execute→Refine   │
    └──┬──────────┬──────────┘
       │          │
  Supabase    Sandbox
  Postgres    Container
  + pgvector  (agent-infra/sandbox)
  + Storage   Python · Node · Shell
              Browser · Files
```

### Backend modules

```
backend/app/
├── core/
│   ├── agent_loop.py       # Plan → Execute → Observe → Refine
│   ├── planner.py          # Prompt → TaskGraph DAG
│   ├── executor.py         # Per-node tool dispatch + LLM observation
│   ├── orchestrator.py     # Celery entry point
│   ├── llm_manager.py      # LiteLLM wrapper, streaming, retries
│   ├── prompt_manager.py   # Jinja2 templates + token budget guard
│   ├── skill_manager.py    # Domain pack generator
│   └── tool_registry.py    # @registry.register decorator
├── sandbox/
│   ├── client.py           # AsyncSandbox SDK wrapper (SandboxSession)
│   └── manager.py          # Per-run session lifecycle
├── tools/                  # python_exec · node_exec · shell_exec
│   ...                     # filesystem · browser · external_api
├── memory/                 # short_term · long_term · semantic
├── events/bus.py           # Redis Pub/Sub + Postgres persistence
├── queue/                  # Celery app + task definitions
└── observability/          # structlog · OpenTelemetry · usage tracking
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI 0.115, SQLAlchemy 2.0 async |
| LLM | LiteLLM — Claude Sonnet 4.6 / Haiku 4.5, GPT-4o Mini |
| Queue | Celery 5 + Redis |
| Database | Supabase Postgres + pgvector |
| Auth | Supabase Auth (JWT) |
| Storage | Supabase Storage (artifacts + skill packs) |
| Sandbox | [agent-infra/sandbox](https://github.com/agent-infra/sandbox) |
| Frontend | Next.js 14 App Router, TypeScript |
| UI | Tailwind CSS, shadcn/ui, React Flow, Zustand, TanStack Query |
| Observability | OpenTelemetry → Jaeger, Prometheus, Grafana |

---

## Quick Start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with Compose v2
- An [Anthropic API key](https://console.anthropic.com/)
- A [Supabase](https://supabase.com/) project (free tier works)

### 1. Clone & configure

```bash
git clone https://github.com/your-org/agentruntime.git
cd agentruntime

cp .env.example .env
# Edit .env — fill in at minimum:
#   ANTHROPIC_API_KEY=sk-ant-...
#   OPENAI_API_KEY=sk-...          (for GPT-4o Mini + embeddings)
#   SUPABASE_URL=https://...
#   SUPABASE_SERVICE_ROLE_KEY=...
#   SUPABASE_ANON_KEY=...
#   NEXT_PUBLIC_SUPABASE_URL=...
#   NEXT_PUBLIC_SUPABASE_ANON_KEY=...
```

### 2. Run the Supabase migration

In your Supabase project → SQL Editor, paste and run:

```
infra/supabase/migrations/0001_initial_schema.sql
```

Also create two Storage buckets: `artifacts` and `skill-packs`.

### 3. Start all services

```bash
docker compose up -d
```

This starts 11 services: `api`, `worker`, `worker-beat`, `frontend`, `sandbox`, `postgres`, `redis`, `jaeger`, `prometheus`, `grafana`, `flower`, `nginx`.

### 4. Open in browser

| URL | Description |
|---|---|
| http://localhost | Frontend |
| http://localhost:8000/docs | API (Swagger UI) |
| http://localhost:5555 | Flower (Celery tasks) |
| http://localhost:3001 | Grafana dashboards |
| http://localhost:16686 | Jaeger traces |

---

## Configuration

All configuration is via environment variables. See [`.env.example`](.env.example) for the full list.

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (Claude models) |
| `OPENAI_API_KEY` | OpenAI API key (GPT-4o Mini + embeddings) |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key (backend) |
| `SUPABASE_ANON_KEY` | Supabase anon key (frontend) |
| `SANDBOX_HOST` | Sandbox container URL (default: `http://sandbox:8080`) |
| `REDIS_URL` | Redis connection string |
| `DATABASE_URL` | Async Postgres connection string |

---

## Development

### Backend

```bash
cd backend

# Install dependencies (requires uv)
uv sync

# Run API locally (without Docker)
uv run uvicorn app.main:app --reload

# Run migrations
uv run alembic upgrade head

# Run tests
uv run pytest tests/ -v

# Run integration tests (requires sandbox container)
uv run pytest tests/ -m integration -v

# Lint / format
uv run ruff check app/
uv run ruff format app/
```

### Frontend

```bash
cd frontend
npm install
npm run dev      # http://localhost:3000
```

---

## API Reference

Base path: `/api/v1` — all endpoints require `Authorization: Bearer <supabase_jwt>`.

### Runs

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/runs` | Create a run; enqueues agent loop; returns `{run_id}` (HTTP 202) |
| `GET` | `/runs` | List runs for tenant |
| `GET` | `/runs/{id}` | Get run detail |
| `DELETE` | `/runs/{id}` | Cancel / delete run |
| `GET` | `/runs/{id}/tasks` | Task nodes for a run |

### WebSocket

```
WS /api/v1/ws/runs/{run_id}
```

Send `{"token": "<jwt>"}` on connect. Receive live event frames:

```json
{
  "event_type": "task.completed",
  "run_id": "...",
  "task_id": "...",
  "payload": { "title": "...", "observation": "..." },
  "timestamp": "2026-04-01T12:00:00Z"
}
```

Event types: `run.started` · `task.planned` · `task.started` · `task.completed` · `task.failed` · `run.refining` · `run.completed` · `run.failed`

### Other endpoints

| Prefix | Resources |
|---|---|
| `/artifacts` | Upload, list, download, delete |
| `/skills` | Skill pack CRUD + async generation |
| `/memory` | Semantic search, insert, list |
| `/tools` | List tools + available models |
| `/admin` | Usage/cost summary, user management |

---

## Sandbox

The execution sandbox is powered by [agent-infra/sandbox](https://github.com/agent-infra/sandbox) — a containerised environment with:

- **Jupyter kernel** — stateful Python execution
- **Bash sessions** — persistent shell state
- **Node.js sessions** — JavaScript execution
- **File operations** — read, write, list, glob, grep
- **Chromium browser** — full browser automation via CDP

Each agent run gets its own `SandboxSession`. Sessions persist for the lifetime of the run and are cleaned up automatically after 60 minutes by a Celery beat task.

```python
# What happens under the hood for each tool:
session = SandboxSession(base_url="http://sandbox:8080")

# python_exec
await session.run_python("import pandas as pd; print(pd.__version__)")

# shell_exec
await session.run_shell("pip install seaborn && echo done")

# node_exec
await session.run_node("console.log(process.version)")

# filesystem
await session.write_file("/home/data.csv", csv_content)
await session.read_file("/home/output.txt")

# browser
await session.browser_navigate("https://example.com")
await session.browser_get_text("body")
```

---

## Skill Packs

Skill packs are LLM-generated domain knowledge bundles that get injected into the planner prompt. Each pack contains:

| File | Contents |
|---|---|
| `rules.md` | Domain constraints and best practices |
| `examples.md` | Worked examples with inputs and outputs |
| `tools.md` | Relevant libraries, APIs, and usage patterns |
| `algorithms.md` | Key algorithms with pseudocode |
| `derivations.md` | Mathematical or logical derivations |
| `index.md` | Line-number index of all files |

Create a skill pack via the UI or API — generation is async (Celery `low` queue).

---

## Multi-Tenancy & SaaS

- Every database row carries `tenant_id`
- Supabase RLS policies enforce isolation at the database layer
- FastAPI `get_current_tenant()` dependency injects tenant context into every request
- `QuotaChecker` dependency returns HTTP 402 when monthly token quota is exceeded
- `tenants.billing_customer_id` column reserved for Stripe integration
- Roles: `owner` · `admin` · `member`

---

## Docker Services

| Service | Port | Description |
|---|---|---|
| `nginx` | 80 | Reverse proxy |
| `api` | 8000 | FastAPI backend |
| `worker` | — | Celery agent loop worker |
| `worker-beat` | — | Celery scheduled tasks |
| `frontend` | 3000 | Next.js frontend |
| `sandbox` | 8080 | agent-infra/sandbox |
| `postgres` | 5432 | Supabase Postgres + pgvector |
| `redis` | 6379 | Broker + event bus + short-term memory |
| `jaeger` | 16686 | Distributed tracing UI |
| `prometheus` | 9090 | Metrics scraping |
| `grafana` | 3001 | Dashboards |
| `flower` | 5555 | Celery task monitor |

---

## Project Structure

```
agentruntime/
├── backend/                  # Python / FastAPI
│   ├── app/
│   │   ├── api/              # REST routes + WebSocket
│   │   ├── core/             # Agent loop, planner, executor, LLM
│   │   ├── sandbox/          # agent-infra/sandbox SDK wrapper
│   │   ├── tools/            # Tool implementations
│   │   ├── memory/           # Short/long/semantic memory
│   │   ├── events/           # Redis Pub/Sub event bus
│   │   ├── queue/            # Celery tasks
│   │   ├── observability/    # Logging, tracing, usage
│   │   ├── models/           # SQLAlchemy ORM models
│   │   └── schemas/          # Pydantic schemas
│   ├── alembic/              # Database migrations
│   └── tests/                # pytest test suite
├── frontend/                 # Next.js 14 / TypeScript
│   └── src/
│       ├── app/              # App Router pages
│       ├── components/       # React components
│       ├── hooks/            # useEventStream, useRun
│       ├── lib/              # API client, Supabase, WebSocket
│       └── store/            # Zustand state
├── infra/
│   ├── docker/               # Dockerfiles
│   ├── nginx/                # nginx.conf
│   ├── supabase/migrations/  # SQL schema + RLS policies
│   ├── prometheus.yml
│   └── grafana/
├── docs/
│   └── local-dev.md          # Detailed dev guide
├── docker-compose.yml
├── Makefile
└── .env.example
```

---

## Roadmap

- [ ] Multi-agent collaboration (agent spawning sub-agents)
- [ ] Autonomous long-running agents with human-in-the-loop checkpoints
- [ ] Self-improving skill packs (agent updates its own domain knowledge)
- [ ] Cross-domain reasoning across multiple skill packs
- [ ] Stripe billing integration
- [ ] Kubernetes Helm chart for production deployment
- [ ] MCP (Model Context Protocol) tool integration via sandbox MCP Hub

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit using [Conventional Commits](https://www.conventionalcommits.org/)
4. Open a pull request

---

## License

[MIT](LICENSE)
