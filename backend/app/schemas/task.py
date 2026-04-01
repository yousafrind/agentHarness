from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TaskNodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str
    tenant_id: str
    parent_id: str | None
    depends_on: list
    title: str
    description: str | None
    tool_name: str | None
    tool_params: dict | None
    tool_result: dict | None
    observation: str | None
    status: str
    retry_count: int
    execution_order: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
