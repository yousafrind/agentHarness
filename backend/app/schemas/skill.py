from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SkillPackCreate(BaseModel):
    name: str
    domain: str
    description: str | None = None


class SkillPackUpdate(BaseModel):
    description: str | None = None
    is_public: bool | None = None


class SkillPackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    name: str
    domain: str
    version: str
    description: str | None
    storage_prefix: str
    index_content: str | None
    is_public: bool
    created_by: str | None
    created_at: datetime
    updated_at: datetime
