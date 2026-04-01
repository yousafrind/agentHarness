"""Event Bus — Redis Pub/Sub with WebSocket forwarding and Postgres persistence."""
from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Callable

import redis.asyncio as aioredis
import structlog

from app.config import get_settings

log = structlog.get_logger(__name__)

# WebSocket connection registry: channel → list of (websocket, callback)
_ws_listeners: dict[str, list] = {}


class EventBus:
    def __init__(self):
        self._redis: aioredis.Redis | None = None

    def _get_redis(self) -> aioredis.Redis:
        if not self._redis:
            self._redis = aioredis.from_url(get_settings().redis_url, decode_responses=True)
        return self._redis

    async def publish(
        self,
        *,
        tenant_id: str,
        run_id: str,
        event_type: str,
        payload: dict,
        task_id: str | None = None,
    ) -> None:
        event = {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "tenant_id": tenant_id,
            "run_id": run_id,
            "task_id": task_id,
            "payload": payload,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        }

        # Publish to Redis channel
        channel = f"events:{tenant_id}:{run_id}"
        try:
            await self._get_redis().publish(channel, json.dumps(event))
        except Exception as exc:
            log.warning("Redis publish failed", error=str(exc))

        # Persist to event_logs
        asyncio.create_task(self._persist(event))

    async def subscribe(self, channel: str, callback: Callable, websocket) -> None:
        """Subscribe a WebSocket to a Redis channel."""
        pubsub = self._get_redis().pubsub()
        await pubsub.subscribe(channel)

        if channel not in _ws_listeners:
            _ws_listeners[channel] = []
        _ws_listeners[channel].append((websocket, callback))

        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    await callback(data)
        finally:
            await pubsub.unsubscribe(channel)

    async def unsubscribe(self, channel: str, websocket) -> None:
        if channel in _ws_listeners:
            _ws_listeners[channel] = [
                (ws, cb) for ws, cb in _ws_listeners[channel] if ws != websocket
            ]

    async def _persist(self, event: dict) -> None:
        from app.db.session import async_session_factory
        from app.models.event_log import EventLog

        try:
            async with async_session_factory() as db:
                log_entry = EventLog(
                    tenant_id=event["tenant_id"],
                    run_id=event.get("run_id"),
                    task_id=event.get("task_id"),
                    event_type=event["event_type"],
                    payload=event.get("payload", {}),
                )
                db.add(log_entry)
                await db.commit()
        except Exception as exc:
            log.warning("Event log persistence failed", error=str(exc))
