"""Orchestrator — top-level entry point called by the Celery worker."""
from __future__ import annotations

import structlog

from app.core.agent_loop import AgentLoop
from app.db.session import async_session_factory

log = structlog.get_logger(__name__)


class Orchestrator:
    async def execute_run(self, run_id: str) -> None:
        async with async_session_factory() as db:
            loop = AgentLoop(db=db)
            await loop.run(run_id)
