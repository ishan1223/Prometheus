"""
Aggregates every versioned endpoint router. This is the one place that
needs to change when a new feature module is added.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import analytics, auth, health, memory, missions, users, websockets

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(missions.router, prefix="/missions", tags=["Missions"])
api_router.include_router(memory.router, prefix="/memory", tags=["Memory"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(websockets.router, prefix="/ws", tags=["Realtime"])
