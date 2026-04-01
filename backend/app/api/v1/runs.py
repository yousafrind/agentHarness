from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.run import Run, RunStatus
from app.schemas.run import RunCreate, RunResponse, RunListResponse
from app.queue.tasks import run_agent_loop

router = APIRouter()


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=RunResponse)
async def create_run(
    payload: RunCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RunResponse:
    run = Run(
        tenant_id=current_user.tenant_id,
        user_id=current_user.user_id,
        prompt=payload.prompt,
        title=payload.title,
        model=payload.model or "anthropic/claude-sonnet-4-6",
        skill_pack_ids=payload.skill_pack_ids or [],
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Enqueue async execution
    run_agent_loop.apply_async(args=[str(run.id)], queue="high")

    return RunResponse.model_validate(run)


@router.get("", response_model=RunListResponse)
async def list_runs(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 20,
    offset: int = 0,
) -> RunListResponse:
    result = await db.execute(
        select(Run)
        .where(Run.tenant_id == current_user.tenant_id)
        .order_by(Run.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    runs = result.scalars().all()
    return RunListResponse(runs=[RunResponse.model_validate(r) for r in runs])


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RunResponse:
    result = await db.execute(
        select(Run).where(Run.id == run_id, Run.tenant_id == current_user.tenant_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunResponse.model_validate(run)


@router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(
    run_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(
        select(Run).where(Run.id == run_id, Run.tenant_id == current_user.tenant_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    await db.delete(run)
    await db.commit()
