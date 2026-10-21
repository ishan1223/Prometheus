import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.department import DepartmentStatus
from app.schemas.agent import AgentRead
from app.schemas.task import TaskRead


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    purpose: str
    status: DepartmentStatus
    review_note: str | None
    created_at: datetime


class DepartmentDetail(DepartmentRead):
    agents: list[AgentRead] = []
    tasks: list[TaskRead] = []
