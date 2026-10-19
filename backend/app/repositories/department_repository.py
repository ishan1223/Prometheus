from app.models.department import Department
from app.repositories.base import BaseRepository
from sqlalchemy.orm import Session


class DepartmentRepository(BaseRepository[Department]):
    def __init__(self, db: Session):
        super().__init__(Department, db)
