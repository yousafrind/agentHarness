from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.skill_pack import SkillPack
from app.schemas.skill import SkillPackCreate, SkillPackResponse, SkillPackUpdate
from app.queue.tasks import generate_skill_pack

router = APIRouter()


@router.get("", response_model=list[SkillPackResponse])
async def list_skills(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SkillPackResponse]:
    result = await db.execute(
        select(SkillPack).where(
            or_(
                SkillPack.tenant_id == current_user.tenant_id,
                SkillPack.is_public.is_(True),
            )
        ).order_by(SkillPack.created_at.desc())
    )
    return [SkillPackResponse.model_validate(s) for s in result.scalars().all()]


@router.post("", status_code=202, response_model=SkillPackResponse)
async def create_skill(
    payload: SkillPackCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SkillPackResponse:
    pack = SkillPack(
        tenant_id=current_user.tenant_id,
        name=payload.name,
        domain=payload.domain,
        description=payload.description,
        storage_prefix=f"{current_user.tenant_id}/skills/{payload.name}",
        created_by=current_user.user_id,
    )
    db.add(pack)
    await db.commit()
    await db.refresh(pack)
    generate_skill_pack.apply_async(args=[str(pack.id)], queue="low")
    return SkillPackResponse.model_validate(pack)


@router.get("/{skill_id}", response_model=SkillPackResponse)
async def get_skill(
    skill_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SkillPackResponse:
    result = await db.execute(
        select(SkillPack).where(
            SkillPack.id == skill_id,
            or_(
                SkillPack.tenant_id == current_user.tenant_id,
                SkillPack.is_public.is_(True),
            ),
        )
    )
    pack = result.scalar_one_or_none()
    if not pack:
        raise HTTPException(status_code=404, detail="Skill pack not found")
    return SkillPackResponse.model_validate(pack)


@router.put("/{skill_id}", response_model=SkillPackResponse)
async def update_skill(
    skill_id: UUID,
    payload: SkillPackUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SkillPackResponse:
    result = await db.execute(
        select(SkillPack).where(
            SkillPack.id == skill_id,
            SkillPack.tenant_id == current_user.tenant_id,
        )
    )
    pack = result.scalar_one_or_none()
    if not pack:
        raise HTTPException(status_code=404, detail="Skill pack not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(pack, field, value)
    await db.commit()
    await db.refresh(pack)
    return SkillPackResponse.model_validate(pack)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(
    skill_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(
        select(SkillPack).where(
            SkillPack.id == skill_id,
            SkillPack.tenant_id == current_user.tenant_id,
        )
    )
    pack = result.scalar_one_or_none()
    if not pack:
        raise HTTPException(status_code=404, detail="Skill pack not found")
    await db.delete(pack)
    await db.commit()
