"""
Live mission updates over WebSocket.

Browsers can't attach an Authorization header to a WebSocket handshake,
so the access token travels as a query parameter instead — the standard
pattern for browser-originated WebSocket auth. Ownership is verified
once at connect time; after that the socket just relays broadcasts, so
no DB session is held open for the connection's lifetime.
"""
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import InvalidTokenError, decode_token
from app.db.session import SessionLocal
from app.models.mission import Mission
from app.services.realtime import get_connection_manager

router = APIRouter()


@router.websocket("/missions/{mission_id}")
async def mission_updates(websocket: WebSocket, mission_id: uuid.UUID, token: str) -> None:
    try:
        payload = decode_token(token, expected_type="access")
        user_id = uuid.UUID(payload["sub"])
    except (InvalidTokenError, ValueError):
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        mission = db.get(Mission, mission_id)
        if mission is None or mission.owner_id != user_id:
            await websocket.close(code=4404)
            return
    finally:
        db.close()

    manager = get_connection_manager()
    await manager.connect(mission_id, websocket)
    try:
        while True:
            # This endpoint is push-only; we still need to await something
            # so the connection stays open and disconnects are detected.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(mission_id, websocket)
