"""Sandbox Manager — per-run SandboxSession lifecycle using agent-infra/sandbox SDK.

Each agent run gets one SandboxSession backed by the agent-infra/sandbox container.
Sessions are keyed by "{tenant_id}:{run_id}" and expire after SESSION_TTL_MINUTES.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import structlog

from app.config import get_settings
from app.sandbox.client import SandboxSession

log = structlog.get_logger(__name__)

# In-memory session registry: session_key → {session, created_at, run_id, tenant_id}
_sessions: dict[str, dict] = {}
_lock = asyncio.Lock()

SESSION_TTL_MINUTES = 60


class SandboxManager:
    def __init__(self):
        self.sandbox_host = get_settings().sandbox_host

    async def get_or_create_session(self, run_id: str, tenant_id: str) -> SandboxSession:
        """Return the existing SandboxSession for this run, or create a new one."""
        key = f"{tenant_id}:{run_id}"

        async with _lock:
            if key in _sessions:
                return _sessions[key]["session"]

            session = SandboxSession(base_url=self.sandbox_host)
            _sessions[key] = {
                "session": session,
                "created_at": datetime.now(tz=timezone.utc),
                "run_id": run_id,
                "tenant_id": tenant_id,
            }
            log.info("Sandbox session created", key=key, host=self.sandbox_host)
            return session

    async def close_session(self, run_id: str, tenant_id: str) -> None:
        key = f"{tenant_id}:{run_id}"
        async with _lock:
            if key in _sessions:
                session = _sessions.pop(key)["session"]
                await session.close()
                log.info("Sandbox session closed", key=key)

    async def cleanup_expired(self) -> None:
        """Close sessions older than SESSION_TTL_MINUTES. Called by Celery beat."""
        cutoff = datetime.now(tz=timezone.utc) - timedelta(minutes=SESSION_TTL_MINUTES)
        expired = [k for k, info in _sessions.items() if info["created_at"] < cutoff]
        for key in expired:
            async with _lock:
                if key in _sessions:
                    session = _sessions.pop(key)["session"]
                    await session.close()
                    log.info("Sandbox session expired and closed", key=key)
