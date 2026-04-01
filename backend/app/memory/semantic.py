"""Semantic memory — pgvector-based embedding search."""
from __future__ import annotations

import json

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.core.llm_manager import LLMManager
from app.models.memory_entry import MemoryEntry, MemoryEmbedding

log = structlog.get_logger(__name__)


class SemanticMemory:
    def __init__(self):
        self.llm = LLMManager()

    async def embed_and_store(self, entry: MemoryEntry, db: AsyncSession) -> None:
        try:
            vector = await self.llm.embed(entry.content)
            embedding = MemoryEmbedding(
                memory_id=entry.id,
                tenant_id=entry.tenant_id,
                user_id=entry.user_id,
                embedding_json=json.dumps(vector),
            )
            db.add(embedding)
            await db.commit()
        except Exception as exc:
            log.warning("Failed to store semantic embedding", error=str(exc))

    async def search(
        self,
        *,
        query: str,
        tenant_id: str,
        user_id: str,
        top_k: int = 5,
        db: AsyncSession,
    ) -> list[MemoryEntry]:
        """Return top-k memory entries by cosine similarity to query."""
        try:
            query_vector = await self.llm.embed(query)
            query_json = json.dumps(query_vector)

            # Use raw SQL for pgvector cosine similarity
            # Requires pgvector extension and the embedding stored as vector type
            # Fallback: use JSON-stored embeddings with Python-side cosine sim
            result = await db.execute(
                select(MemoryEntry)
                .join(MemoryEmbedding, MemoryEmbedding.memory_id == MemoryEntry.id)
                .where(
                    MemoryEmbedding.tenant_id == tenant_id,
                    MemoryEmbedding.user_id == user_id,
                )
                .limit(top_k * 3)  # Fetch extra for Python-side re-ranking
            )
            entries_with_embeddings = result.scalars().all()

            if not entries_with_embeddings:
                return []

            # Python-side cosine similarity (fallback until pgvector VECTOR column is ready)
            scored = []
            for entry in entries_with_embeddings:
                emb_result = await db.execute(
                    select(MemoryEmbedding).where(MemoryEmbedding.memory_id == entry.id)
                )
                emb = emb_result.scalar_one_or_none()
                if emb:
                    vec = json.loads(emb.embedding_json)
                    sim = self._cosine_similarity(query_vector, vec)
                    scored.append((entry, sim))

            scored.sort(key=lambda x: x[1], reverse=True)
            return [e for e, _ in scored[:top_k]]

        except Exception as exc:
            log.warning("Semantic search failed", error=str(exc))
            # Graceful fallback: return recent entries
            result = await db.execute(
                select(MemoryEntry)
                .where(MemoryEntry.tenant_id == tenant_id, MemoryEntry.user_id == user_id)
                .order_by(MemoryEntry.created_at.desc())
                .limit(top_k)
            )
            return list(result.scalars().all())

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)
