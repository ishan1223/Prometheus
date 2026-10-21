import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.agent import AgentRole, AgentStatus


class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    department_id: uuid.UUID | None
    role: AgentRole
    title: str
    responsibilities: str
    status: AgentStatus
    created_at: datetime
