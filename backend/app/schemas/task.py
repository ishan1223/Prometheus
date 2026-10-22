import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.task import TaskStatus


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    department_id: uuid.UUID | None
    agent_id: uuid.UUID | None
    title: str
    description: str
    sequence: int
    status: TaskStatus
    result: str | None
    created_at: datetime
    updated_at: datetime
