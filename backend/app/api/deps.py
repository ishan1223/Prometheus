"""
Shared FastAPI dependencies: DB session wiring, repository/service
factories, and the `get_current_user` guard used by protected routes.

Centralizing these is what makes the DI graph explicit and swappable —
e.g. a test can override `get_db` with an in-memory session without
touching a single endpoint.
"""
import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import InvalidTokenError, decode_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.artifact_repository import ArtifactRepository
from app.repositories.mission_repository import MissionRepository
from app.repositories.memory_repository import MemoryRepository
from app.repositories.user_repository import UserRepository
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService
from app.services.memory_service import MemoryService
from app.services.mission_service import MissionService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_user_repository(db: DbSession) -> UserRepository:
    return UserRepository(db)


def get_auth_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> AuthService:
    return AuthService(user_repository)


def get_mission_repository(db: DbSession) -> MissionRepository:
    return MissionRepository(db)


def get_artifact_repository(db: DbSession) -> ArtifactRepository:
    return ArtifactRepository(db)


def get_mission_service(
    mission_repository: Annotated[MissionRepository, Depends(get_mission_repository)],
) -> MissionService:
    return MissionService(mission_repository)


def get_memory_repository(db: DbSession) -> MemoryRepository:
    return MemoryRepository(db)


def get_memory_service(
    memory_repository: Annotated[MemoryRepository, Depends(get_memory_repository)],
) -> MemoryService:
    return MemoryService(memory_repository)


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_error

    try:
        payload = decode_token(token, expected_type="access")
        user_id = uuid.UUID(payload["sub"])
    except (InvalidTokenError, ValueError) as exc:
        raise credentials_error from exc

    user = user_repository.get(user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(current_user: CurrentUser) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action requires administrator privileges.",
        )
    return current_user


def get_analytics_service(db: DbSession) -> AnalyticsService:
    return AnalyticsService(db)
