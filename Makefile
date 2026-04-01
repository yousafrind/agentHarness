.PHONY: up down build logs migrate seed test lint fmt install

# ── Docker Compose ─────────────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f api worker

# ── Backend ────────────────────────────────────────────────────────────────
install:
	cd backend && uv sync

migrate:
	cd backend && uv run alembic upgrade head

migrate-create:
	cd backend && uv run alembic revision --autogenerate -m "$(name)"

test:
	cd backend && uv run pytest tests/ -v

lint:
	cd backend && uv run ruff check app/

fmt:
	cd backend && uv run ruff format app/

# ── Frontend ───────────────────────────────────────────────────────────────
fe-install:
	cd frontend && npm install

fe-dev:
	cd frontend && npm run dev

fe-build:
	cd frontend && npm run build

# ── Dev shortcuts ──────────────────────────────────────────────────────────
dev: up
	@echo "Services started."
	@echo "  API:      http://localhost:8000/docs"
	@echo "  Frontend: http://localhost:3000"
	@echo "  Flower:   http://localhost:5555"
	@echo "  Grafana:  http://localhost:3001"
	@echo "  Jaeger:   http://localhost:16686"
