from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.artifact import Artifact
from app.schemas.artifact import ArtifactResponse
from app.artifacts.manager import ArtifactManager

router = APIRouter()


@router.get("", response_model=list[ArtifactResponse])
async def list_artifacts(
    run_id: UUID | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ArtifactResponse]:
    query = select(Artifact).where(Artifact.tenant_id == current_user.tenant_id)
    if run_id:
        query = query.where(Artifact.run_id == run_id)
    result = await db.execute(query.order_by(Artifact.created_at.desc()))
    artifacts = result.scalars().all()
    manager = ArtifactManager()
    return [
        ArtifactResponse(
            **{k: v for k, v in ArtifactResponse.model_validate(a).model_dump().items()},
            download_url=manager.get_signed_url(a.storage_path),
        )
        for a in artifacts
    ]


@router.get("/{artifact_id}", response_model=ArtifactResponse)
async def get_artifact(
    artifact_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ArtifactResponse:
    result = await db.execute(
        select(Artifact).where(
            Artifact.id == artifact_id,
            Artifact.tenant_id == current_user.tenant_id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    manager = ArtifactManager()
    response = ArtifactResponse.model_validate(artifact)
    response.download_url = manager.get_signed_url(artifact.storage_path)
    return response


@router.post("/upload", response_model=ArtifactResponse)
async def upload_artifact(
    run_id: UUID,
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ArtifactResponse:
    manager = ArtifactManager()
    artifact = await manager.upload(
        file=file,
        run_id=str(run_id),
        tenant_id=current_user.tenant_id,
        db=db,
    )
    response = ArtifactResponse.model_validate(artifact)
    response.download_url = manager.get_signed_url(artifact.storage_path)
    return response


@router.delete("/{artifact_id}", status_code=204)
async def delete_artifact(
    artifact_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(
        select(Artifact).where(
            Artifact.id == artifact_id,
            Artifact.tenant_id == current_user.tenant_id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    manager = ArtifactManager()
    manager.delete(artifact.storage_path)
    await db.delete(artifact)
    await db.commit()
