"""
In-process WebSocket pub/sub for live mission updates.

Scoped to a single backend process by design — correct for the current
single-instance deployment. Redis is already in the stack (see
docker-compose.yml) for exactly the reason a future multi-instance
deployment would need it: swap this module's broadcast() for a Redis
pub/sub publish and have each instance's ConnectionManager subscribe,
with zero change to any call site (orchestration_service and the
WebSocket endpoint are the only two things that touch this module).
"""
import asyncio
import uuid
from collections import defaultdict

from fastapi import WebSocket

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(self):
        self._connections: dict[uuid.UUID, list[WebSocket]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def connect(self, mission_id: uuid.UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[mission_id].append(websocket)

    async def disconnect(self, mission_id: uuid.UUID, websocket: WebSocket) -> None:
        async with self._lock:
            connections = self._connections.get(mission_id, [])
            if websocket in connections:
                connections.remove(websocket)
            if not connections and mission_id in self._connections:
                del self._connections[mission_id]

    async def broadcast(self, mission_id: uuid.UUID, message: dict) -> None:
        connections = list(self._connections.get(mission_id, []))
        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception as exc:  # noqa: BLE001 — a dead socket must never break orchestration
                logger.warning("realtime.broadcast_failed", mission_id=str(mission_id), error=str(exc))


_manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    return _manager
