from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ArtifactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    run_id: str
    task_id: str | None
    filename: str
    mime_type: str
    size_bytes: int
    storage_path: str
    artifact_type: str
    created_at: datetime
    download_url: str | None = None
