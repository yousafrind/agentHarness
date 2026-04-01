FROM python:3.12-slim

WORKDIR /app

RUN pip install uv --no-cache-dir

COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev

COPY . .

# Default command overridden by docker-compose
CMD ["uv", "run", "celery", "-A", "app.queue.manager", "worker", "-Q", "high,default,low", "--loglevel=info"]
