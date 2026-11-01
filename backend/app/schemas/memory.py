import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.memory_entry import MemoryKind


class MemoryEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_mission_id: uuid.UUID | None
    kind: MemoryKind
    title: str
    content: str
    created_at: datetime


class MemoryEntryWithScore(MemoryEntryRead):
    relevance: float
