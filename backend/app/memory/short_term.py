"""Short-term memory — Redis-backed session context, TTL-bounded."""
from __future__ import annotations

import json

import redis.asyncio as aioredis

from app.config import get_settings

SESSION_TTL_SECONDS = 3600  # 1 hour


class ShortTermMemory:
    def __init__(self):
        self._redis: aioredis.Redis | None = None

    def _get_redis(self) -> aioredis.Redis:
        if not self._redis:
            self._redis = aioredis.from_url(get_settings().redis_url, decode_responses=True)
        return self._redis

    async def set(self, run_id: str, key: str, value: str) -> None:
        r = self._get_redis()
        field = f"run:{run_id}:context"
        await r.hset(field, key, value)
        await r.expire(field, SESSION_TTL_SECONDS)

    async def get(self, run_id: str, key: str) -> str | None:
        return await self._get_redis().hget(f"run:{run_id}:context", key)

    async def get_all(self, run_id: str) -> dict:
        return await self._get_redis().hgetall(f"run:{run_id}:context") or {}

    async def append_observation(self, run_id: str, observation: str) -> None:
        r = self._get_redis()
        key = f"run:{run_id}:observations"
        await r.rpush(key, observation)
        await r.expire(key, SESSION_TTL_SECONDS)

    async def get_observations(self, run_id: str) -> list[str]:
        return await self._get_redis().lrange(f"run:{run_id}:observations", 0, -1) or []
