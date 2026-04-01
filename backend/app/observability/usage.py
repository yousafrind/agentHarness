"""LLM usage tracking — records every LLM call to the llm_usage table."""
from __future__ import annotations

import asyncio
from typing import Any

import structlog

log = structlog.get_logger(__name__)


async def record_usage(
    *,
    tenant_id: str,
    model: str,
    tokens_in: int,
    tokens_out: int,
    cost_usd: float,
    run_id: str | None = None,
    task_id: str | None = None,
    purpose: str | None = None,
    user_id: str | None = None,
) -> None:
    from app.db.session import async_session_factory
    from app.models.llm_usage import LLMUsage

    try:
        async with async_session_factory() as db:
            record = LLMUsage(
                tenant_id=tenant_id,
                user_id=user_id,
                run_id=run_id,
                task_id=task_id,
                model=model,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost_usd=cost_usd,
                purpose=purpose,
            )
            db.add(record)
            await db.commit()
    except Exception as exc:
        log.warning("Failed to record LLM usage", error=str(exc))
