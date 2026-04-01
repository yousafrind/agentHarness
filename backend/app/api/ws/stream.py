import json
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.db.supabase import get_supabase_client
from app.events.bus import EventBus
from app.models.event_log import EventLog
from sqlalchemy import select

router = APIRouter()


@router.websocket("/runs/{run_id}")
async def run_event_stream(websocket: WebSocket, run_id: str):
    await websocket.accept()

    # Authenticate via initial message {token: "..."}
    try:
        init = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        token = init.get("token", "")
        supabase = get_supabase_client()
        user_response = supabase.auth.get_user(token)
        if not user_response.user:
            await websocket.close(code=4001)
            return
        tenant_id = user_response.user.user_metadata.get(
            "tenant_id", user_response.user.id
        )
    except Exception:
        await websocket.close(code=4001)
        return

    # Replay missed events from event_logs
    async with async_session_factory() as db:
        result = await db.execute(
            select(EventLog)
            .where(EventLog.run_id == run_id, EventLog.tenant_id == str(tenant_id))
            .order_by(EventLog.created_at)
        )
        for log in result.scalars().all():
            await websocket.send_json({
                "event_id": str(log.id),
                "event_type": log.event_type,
                "run_id": run_id,
                "payload": log.payload,
                "timestamp": log.created_at.isoformat(),
                "replayed": True,
            })

    # Subscribe to live events
    bus = EventBus()
    channel = f"events:{tenant_id}:{run_id}"

    async def on_message(message: dict):
        try:
            await websocket.send_json(message)
        except Exception:
            pass

    try:
        await bus.subscribe(channel, on_message, websocket)
    except WebSocketDisconnect:
        pass
    finally:
        await bus.unsubscribe(channel, websocket)
