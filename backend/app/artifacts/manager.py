"""Artifact Manager — Supabase Storage upload/download/signed URLs."""
from __future__ import annotations

import mimetypes
from io import BytesIO

import structlog
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.supabase import get_supabase_client
from app.models.artifact import Artifact

log = structlog.get_logger(__name__)

BUCKET = "artifacts"
SIGNED_URL_EXPIRY = 3600  # 1 hour


class ArtifactManager:
    def __init__(self):
        self._supabase = get_supabase_client()

    async def upload(
        self,
        *,
        file: UploadFile,
        run_id: str,
        tenant_id: str,
        task_id: str | None = None,
        db: AsyncSession,
    ) -> Artifact:
        content = await file.read()
        filename = file.filename or "artifact"
        mime_type = file.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        storage_path = f"{tenant_id}/{run_id}/{filename}"

        try:
            self._supabase.storage.from_(BUCKET).upload(
                storage_path,
                content,
                file_options={"content-type": mime_type, "upsert": "true"},
            )
        except Exception as exc:
            log.error("Supabase Storage upload failed", error=str(exc))
            raise

        artifact = Artifact(
            tenant_id=tenant_id,
            run_id=run_id,
            task_id=task_id,
            filename=filename,
            mime_type=mime_type,
            size_bytes=len(content),
            storage_path=storage_path,
            artifact_type=self._classify(mime_type),
        )
        db.add(artifact)
        await db.commit()
        await db.refresh(artifact)
        return artifact

    def get_signed_url(self, storage_path: str) -> str | None:
        try:
            response = self._supabase.storage.from_(BUCKET).create_signed_url(
                storage_path, SIGNED_URL_EXPIRY
            )
            return response.get("signedURL")
        except Exception as exc:
            log.warning("Failed to generate signed URL", error=str(exc))
            return None

    def delete(self, storage_path: str) -> None:
        try:
            self._supabase.storage.from_(BUCKET).remove([storage_path])
        except Exception as exc:
            log.warning("Supabase Storage delete failed", error=str(exc))

    @staticmethod
    def _classify(mime_type: str) -> str:
        if mime_type.startswith("image/"):
            return "image"
        if mime_type == "application/pdf":
            return "pdf"
        if mime_type in ("text/csv", "application/json", "application/vnd.ms-excel"):
            return "data"
        if "text/" in mime_type or "code" in mime_type:
            return "code"
        return "file"
