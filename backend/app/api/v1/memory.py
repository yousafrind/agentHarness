from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.memory_entry import MemoryEntry
from app.schemas.memory import MemoryEntryCreate, MemoryEntryResponse, MemorySearchRequest
from app.memory.semantic import SemanticMemory

router = APIRouter()


@router.post("/search", response_model=list[MemoryEntryResponse])
async def search_memory(
    payload: MemorySearchRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MemoryEntryResponse]:
    semantic = SemanticMemory()
    results = await semantic.search(
        query=payload.query,
        tenant_id=current_user.tenant_id,
        user_id=payload.user_id or current_user.user_id,
        top_k=payload.top_k,
        db=db,
    )
    return [MemoryEntryResponse.model_validate(r) for r in results]


@router.post("", response_model=MemoryEntryResponse, status_code=201)
async def create_memory(
    payload: MemoryEntryCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MemoryEntryResponse:
    entry = MemoryEntry(
        tenant_id=current_user.tenant_id,
        user_id=current_user.user_id,
        run_id=str(payload.run_id) if payload.run_id else None,
        memory_type=payload.memory_type,
        content=payload.content,
        metadata_=payload.metadata or {},
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    # Async embed in background
    semantic = SemanticMemory()
    await semantic.embed_and_store(entry, db)
    return MemoryEntryResponse.model_validate(entry)


@router.get("", response_model=list[MemoryEntryResponse])
async def list_memory(
    user_id: str | None = None,
    memory_type: str | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MemoryEntryResponse]:
    query = select(MemoryEntry).where(MemoryEntry.tenant_id == current_user.tenant_id)
    if user_id:
        query = query.where(MemoryEntry.user_id == user_id)
    if memory_type:
        query = query.where(MemoryEntry.memory_type == memory_type)
    result = await db.execute(query.order_by(MemoryEntry.created_at.desc()).limit(100))
    return [MemoryEntryResponse.model_validate(e) for e in result.scalars().all()]


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(
        select(MemoryEntry).where(
            MemoryEntry.id == memory_id,
            MemoryEntry.tenant_id == current_user.tenant_id,
        )
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    await db.delete(entry)
    await db.commit()
