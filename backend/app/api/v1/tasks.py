from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.task_node import TaskNode
from app.models.run import Run
from app.schemas.task import TaskNodeResponse

router = APIRouter()


@router.get("/{run_id}/tasks", response_model=list[TaskNodeResponse])
async def list_tasks(
    run_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskNodeResponse]:
    # Verify run belongs to tenant
    run_result = await db.execute(
        select(Run).where(Run.id == run_id, Run.tenant_id == current_user.tenant_id)
    )
    if not run_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Run not found")

    result = await db.execute(
        select(TaskNode)
        .where(TaskNode.run_id == run_id)
        .order_by(TaskNode.execution_order)
    )
    return [TaskNodeResponse.model_validate(t) for t in result.scalars().all()]


@router.get("/{run_id}/tasks/{task_id}", response_model=TaskNodeResponse)
async def get_task(
    run_id: UUID,
    task_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskNodeResponse:
    result = await db.execute(
        select(TaskNode).where(
            TaskNode.id == task_id,
            TaskNode.run_id == run_id,
            TaskNode.tenant_id == current_user.tenant_id,
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskNodeResponse.model_validate(task)
