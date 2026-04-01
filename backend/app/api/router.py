from fastapi import APIRouter

from app.api.v1 import runs, tasks, artifacts, skills, memory, tools, admin, auth
from app.api.ws import stream

api_router = APIRouter()

# REST v1
api_router.include_router(auth.router, prefix="/v1/auth", tags=["auth"])
api_router.include_router(runs.router, prefix="/v1/runs", tags=["runs"])
api_router.include_router(tasks.router, prefix="/v1/runs", tags=["tasks"])
api_router.include_router(artifacts.router, prefix="/v1/artifacts", tags=["artifacts"])
api_router.include_router(skills.router, prefix="/v1/skills", tags=["skills"])
api_router.include_router(memory.router, prefix="/v1/memory", tags=["memory"])
api_router.include_router(tools.router, prefix="/v1/tools", tags=["tools"])
api_router.include_router(admin.router, prefix="/v1/admin", tags=["admin"])

# WebSocket
api_router.include_router(stream.router, prefix="/v1/ws", tags=["websocket"])
