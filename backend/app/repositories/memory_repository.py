import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.memory_entry import MemoryEntry
from app.repositories.base import BaseRepository


class MemoryRepository(BaseRepository[MemoryEntry]):
    def __init__(self, db: Session):
        super().__init__(MemoryEntry, db)

    def get_many(self, ids: list[uuid.UUID]) -> list[MemoryEntry]:
        if not ids:
            return []
        stmt = select(MemoryEntry).where(MemoryEntry.id.in_(ids))
        return list(self.db.scalars(stmt).all())

    def list_recent(self, limit: int = 50) -> list[MemoryEntry]:
        stmt = select(MemoryEntry).order_by(MemoryEntry.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())
