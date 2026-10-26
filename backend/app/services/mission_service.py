"""
Thin service for mission CRUD. The actual "thinking" work lives in
orchestration_service.py, dispatched as a background task right after
creation — this service only owns persistence and access control.
"""
import uuid

from app.models.mission import Mission
from app.models.user import User
from app.repositories.mission_repository import MissionRepository
from app.schemas.mission import MissionCreate


class MissionAccessError(Exception):
    pass


class MissionService:
    def __init__(self, mission_repository: MissionRepository):
        self.mission_repository = mission_repository

    def create(self, payload: MissionCreate, owner: User) -> Mission:
        mission = Mission(owner_id=owner.id, objective=payload.objective)
        return self.mission_repository.create(mission)

    def get_owned(self, mission_id: uuid.UUID, owner: User) -> Mission:
        mission = self.mission_repository.get_with_details(mission_id)
        if mission is None:
            raise MissionAccessError("Mission not found.")
        if mission.owner_id != owner.id:
            raise MissionAccessError("Mission not found.")
        return mission

    def list_owned(self, owner: User) -> list[Mission]:
        return self.mission_repository.list_by_owner(owner.id)
