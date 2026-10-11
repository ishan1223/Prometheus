"""
Liveness/readiness probes for Docker healthchecks and Kubernetes later.
Deliberately dependency-free (`/health`) vs DB-checking (`/health/ready`)
so an orchestrator can distinguish "process is up" from "can serve traffic".
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import DbSession
from app.core.config import settings

router = APIRouter()


@router.get("/health")
def liveness() -> dict:
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


@router.get("/health/ready")
def readiness(db: DbSession) -> dict:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database is not reachable: {exc}",
        ) from exc
    return {"status": "ready"}
