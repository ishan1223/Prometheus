import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.artifact import Artifact
from app.repositories.base import BaseRepository


class ArtifactRepository(BaseRepository[Artifact]):
    def __init__(self, db: Session):
        super().__init__(Artifact, db)

    def list_by_mission(self, mission_id: uuid.UUID) -> list[Artifact]:
        stmt = select(Artifact).where(Artifact.mission_id == mission_id).order_by(Artifact.created_at)
        return list(self.db.scalars(stmt).all())
