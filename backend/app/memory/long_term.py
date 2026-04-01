"""Long-term memory — Postgres-backed user history."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.memory_entry import MemoryEntry


class LongTermMemory:
    async def save(
        self,
        *,
        tenant_id: str,
        user_id: str,
        run_id: str | None,
        memory_type: str,
        content: str,
        metadata: dict | None = None,
        db: AsyncSession,
    ) -> MemoryEntry:
        entry = MemoryEntry(
            tenant_id=tenant_id,
            user_id=user_id,
            run_id=run_id,
            memory_type=memory_type,
            content=content,
            metadata_=metadata or {},
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    async def get_recent(
        self,
        *,
        tenant_id: str,
        user_id: str,
        limit: int = 20,
        db: AsyncSession,
    ) -> list[MemoryEntry]:
        result = await db.execute(
            select(MemoryEntry)
            .where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.user_id == user_id,
            )
            .order_by(MemoryEntry.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
