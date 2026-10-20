import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    def __init__(self, db: Session):
        super().__init__(Task, db)

    def list_by_department(self, department_id: uuid.UUID) -> list[Task]:
        stmt = select(Task).where(Task.department_id == department_id).order_by(Task.sequence)
        return list(self.db.scalars(stmt).all())
