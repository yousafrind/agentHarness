from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RunCreate(BaseModel):
    prompt: str
    title: str | None = None
    model: str | None = None
    skill_pack_ids: list[str] | None = None


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    user_id: str
    title: str | None
    prompt: str
    status: str
    result_summary: str | None = None
    error_message: str | None = None
    model: str
    skill_pack_ids: list
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class RunListResponse(BaseModel):
    runs: list[RunResponse]
