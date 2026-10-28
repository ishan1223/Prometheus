"""
Mission lifecycle endpoints. Creating a mission returns 202 with status
"pending" and schedules the orchestration pipeline as a background task.
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import Response

from app.api.deps import CurrentUser, get_artifact_repository, get_mission_service
from app.repositories.artifact_repository import ArtifactRepository
from app.schemas.mission import MissionCreate, MissionDetail, MissionRead
from app.services.mission_service import MissionAccessError, MissionService
from app.services.orchestration_service import run_mission_pipeline

router = APIRouter()

MissionSvc = Annotated[MissionService, Depends(get_mission_service)]
ArtifactRepo = Annotated[ArtifactRepository, Depends(get_artifact_repository)]


@router.post("", response_model=MissionRead, status_code=status.HTTP_202_ACCEPTED)
def create_mission(
    payload: MissionCreate,
    current_user: CurrentUser,
    mission_service: MissionSvc,
    background_tasks: BackgroundTasks,
) -> MissionRead:
    mission = mission_service.create(payload, current_user)
    background_tasks.add_task(run_mission_pipeline, mission.id)
    return MissionRead.model_validate(mission)


@router.get("", response_model=list[MissionRead])
def list_missions(current_user: CurrentUser, mission_service: MissionSvc) -> list[MissionRead]:
    missions = mission_service.list_owned(current_user)
    return [MissionRead.model_validate(m) for m in missions]


@router.get("/{mission_id}", response_model=MissionDetail)
def get_mission(
    mission_id: uuid.UUID, current_user: CurrentUser, mission_service: MissionSvc
) -> MissionDetail:
    try:
        mission = mission_service.get_owned(mission_id, current_user)
    except MissionAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return MissionDetail.model_validate(mission)


@router.get("/{mission_id}/artifacts/{artifact_id}/download")
def download_artifact(
    mission_id: uuid.UUID,
    artifact_id: uuid.UUID,
    current_user: CurrentUser,
    mission_service: MissionSvc,
    artifact_repository: ArtifactRepo,
) -> Response:
    try:
        mission_service.get_owned(mission_id, current_user)  # raises if not the owner
    except MissionAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    artifact = artifact_repository.get(artifact_id)
    if artifact is None or artifact.mission_id != mission_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found.")

    return Response(
        content=artifact.content,
        media_type=artifact.content_type,
        headers={"Content-Disposition": f'attachment; filename="{artifact.filename}"'},
    )
