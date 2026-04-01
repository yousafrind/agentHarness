from fastapi import APIRouter, Depends

from app.core.tool_registry import registry
from app.config import get_settings
from app.dependencies import CurrentUser, get_current_user

router = APIRouter()


@router.get("")
async def list_tools(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    return {"tools": registry.list_tools()}


@router.get("/models")
async def list_models(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    return {"models": get_settings().available_models}
