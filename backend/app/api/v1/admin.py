from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.dependencies import CurrentUser, get_current_user, get_db, require_role
from app.models.llm_usage import LLMUsage

router = APIRouter()


@router.get("/usage")
async def get_usage(
    current_user: CurrentUser = Depends(require_role("owner", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(
            func.sum(LLMUsage.tokens_in).label("total_tokens_in"),
            func.sum(LLMUsage.tokens_out).label("total_tokens_out"),
            func.sum(LLMUsage.cost_usd).label("total_cost_usd"),
            func.count(LLMUsage.id).label("total_calls"),
        ).where(LLMUsage.tenant_id == current_user.tenant_id)
    )
    row = result.one()
    return {
        "tenant_id": current_user.tenant_id,
        "total_tokens_in": int(row.total_tokens_in or 0),
        "total_tokens_out": int(row.total_tokens_out or 0),
        "total_cost_usd": float(row.total_cost_usd or 0),
        "total_calls": int(row.total_calls or 0),
    }
