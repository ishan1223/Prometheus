"""
Mission pipeline tests, run entirely against the simulated LLM provider
(forced in conftest.py via LLM_PROVIDER=simulated) so the suite never
makes a real network call or requires an API key.

Two things make these tests less than obvious:

1. `run_mission_pipeline` opens its own DB session via `SessionLocal()`
   — it has to, since it runs as a background task after the request-
   scoped session is already closed. In production that's bound to the
   real configured database; in tests it must be monkeypatched to a
   sessionmaker on the SAME in-memory engine the test client uses, or
   the pipeline silently operates on an empty, unrelated database.

2. Starlette's `TestClient` executes `BackgroundTasks` synchronously as
   part of the request/response cycle — the pipeline has already run by
   the time `client.post(...)` returns. So the `SessionLocal` patch must
   be applied *before* the request is made, not after.
"""
import uuid

import pytest

from app.models.agent import AgentRole
from app.models.department import DepartmentStatus
from app.models.mission import Mission, MissionStatus
from app.models.task import TaskStatus
from app.services import orchestration_service


def _register_and_login(client, email="founder@prometheus.ai"):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Founder", "password": "supersecret123"},
    )
    login = client.post(
        "/api/v1/auth/login", data={"username": email, "password": "supersecret123"}
    )
    return login.json()["access_token"]


def test_create_mission_returns_202_pending(client, patched_orchestration_session):
    token = _register_and_login(client)
    response = client.post(
        "/api/v1/missions",
        headers={"Authorization": f"Bearer {token}"},
        json={"objective": "Build a referral program to grow our user base"},
    )
    assert response.status_code == 202
    assert response.json()["objective"] == "Build a referral program to grow our user base"


def test_create_mission_rejects_short_objective(client, patched_orchestration_session):
    token = _register_and_login(client)
    response = client.post(
        "/api/v1/missions",
        headers={"Authorization": f"Bearer {token}"},
        json={"objective": "too short"},
    )
    assert response.status_code == 422


def test_list_missions_requires_auth(client):
    response = client.get("/api/v1/missions")
    assert response.status_code == 401


def test_full_pipeline_completes_with_org_and_tasks(client, patched_orchestration_session):
    token = _register_and_login(client, email="pipeline@prometheus.ai")

    # By the time this returns, the background pipeline has already run
    # to completion (see fixture docstring above).
    create_resp = client.post(
        "/api/v1/missions",
        headers={"Authorization": f"Bearer {token}"},
        json={"objective": "Design a customer onboarding email sequence"},
    )
    mission_id = uuid.UUID(create_resp.json()["id"])

    db = patched_orchestration_session()
    try:
        mission = db.get(Mission, mission_id)
        assert mission.status == MissionStatus.COMPLETED
        assert mission.title
        assert mission.strategy_note
        assert mission.summary
        assert mission.error_message is None

        assert len(mission.departments) >= 1
        assert all(d.status == DepartmentStatus.COMPLETED for d in mission.departments)
        assert all(d.review_note for d in mission.departments)

        board_members = [a for a in mission.agents if a.role == AgentRole.BOARD]
        assert len(board_members) == 5  # CEO, CTO, Chief Architect, COO, Chief Scientist

        assert len(mission.tasks) >= 1
        assert all(t.status == TaskStatus.COMPLETED for t in mission.tasks)
        assert all(t.result for t in mission.tasks)
    finally:
        db.close()


@pytest.mark.asyncio
async def test_pipeline_handles_missing_mission_gracefully(patched_orchestration_session):
    # Should log and return, never raise — a background task that throws
    # would otherwise crash silently with no trace of what happened.
    await orchestration_service.run_mission_pipeline(uuid.uuid4())
