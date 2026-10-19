import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.mission import Mission
from app.repositories.base import BaseRepository


class MissionRepository(BaseRepository[Mission]):
    def __init__(self, db: Session):
        super().__init__(Mission, db)

    def get_with_details(self, mission_id: uuid.UUID) -> Mission | None:
        stmt = (
            select(Mission)
            .where(Mission.id == mission_id)
            .options(
                selectinload(Mission.departments),
                selectinload(Mission.agents),
                selectinload(Mission.tasks),
                selectinload(Mission.artifacts),
            )
        )
        return self.db.scalars(stmt).first()

    def list_by_owner(self, owner_id: uuid.UUID, skip: int = 0, limit: int = 50) -> list[Mission]:
        stmt = (
            select(Mission)
            .where(Mission.owner_id == owner_id)
            .order_by(Mission.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
