from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MemoryEntryCreate(BaseModel):
    memory_type: str  # long_term | observation | preference
    content: str
    run_id: UUID | None = None
    metadata: dict | None = None


class MemorySearchRequest(BaseModel):
    query: str
    top_k: int = 5
    user_id: str | None = None


class MemoryEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    user_id: str
    run_id: str | None
    memory_type: str
    content: str
    created_at: datetime
