"""
Tests for the in-process WebSocket connection manager. Uses a minimal
fake WebSocket rather than a real connection — the ConnectionManager's
job is bookkeeping (who's subscribed to which mission) and fan-out; that
doesn't require an actual socket to verify.
"""
import uuid

import pytest

from app.services.realtime import ConnectionManager


class FakeWebSocket:
    def __init__(self, fail_on_send: bool = False):
        self.sent: list[dict] = []
        self.accepted = False
        self.fail_on_send = fail_on_send

    async def accept(self):
        self.accepted = True

    async def send_json(self, message: dict):
        if self.fail_on_send:
            raise RuntimeError("connection closed")
        self.sent.append(message)


@pytest.mark.asyncio
async def test_connect_accepts_and_registers():
    manager = ConnectionManager()
    mission_id = uuid.uuid4()
    ws = FakeWebSocket()

    await manager.connect(mission_id, ws)
    assert ws.accepted
    assert ws in manager._connections[mission_id]


@pytest.mark.asyncio
async def test_broadcast_reaches_only_subscribers_of_that_mission():
    manager = ConnectionManager()
    mission_a, mission_b = uuid.uuid4(), uuid.uuid4()
    ws_a, ws_b = FakeWebSocket(), FakeWebSocket()

    await manager.connect(mission_a, ws_a)
    await manager.connect(mission_b, ws_b)

    await manager.broadcast(mission_a, {"type": "status", "status": "completed"})

    assert ws_a.sent == [{"type": "status", "status": "completed"}]
    assert ws_b.sent == []


@pytest.mark.asyncio
async def test_disconnect_removes_subscriber():
    manager = ConnectionManager()
    mission_id = uuid.uuid4()
    ws = FakeWebSocket()

    await manager.connect(mission_id, ws)
    await manager.disconnect(mission_id, ws)

    assert mission_id not in manager._connections


@pytest.mark.asyncio
async def test_broadcast_survives_a_dead_connection():
    """A closed/broken socket must never take down the whole broadcast —
    orchestration calls this synchronously in its own pipeline and can't
    have a UI disconnect fail a mission."""
    manager = ConnectionManager()
    mission_id = uuid.uuid4()
    dead_ws = FakeWebSocket(fail_on_send=True)
    live_ws = FakeWebSocket()

    await manager.connect(mission_id, dead_ws)
    await manager.connect(mission_id, live_ws)

    await manager.broadcast(mission_id, {"type": "status", "status": "executing"})

    assert live_ws.sent == [{"type": "status", "status": "executing"}]
