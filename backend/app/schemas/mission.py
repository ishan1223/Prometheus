import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.mission import MissionStatus
from app.schemas.agent import AgentRead
from app.schemas.artifact import ArtifactRead
from app.schemas.department import DepartmentRead
from app.schemas.task import TaskRead


class MissionCreate(BaseModel):
    objective: str = Field(min_length=10, max_length=2000)


class MissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    objective: str
    status: MissionStatus
    strategy_note: str | None
    summary: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class MissionDetail(MissionRead):
    departments: list[DepartmentRead] = []
    agents: list[AgentRead] = []
    tasks: list[TaskRead] = []
    artifacts: list[ArtifactRead] = []
