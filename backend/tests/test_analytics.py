"""
Analytics tests run against a real completed mission (via the simulated
pipeline, same pattern as test_missions.py) so the aggregate numbers are
checked against actual data, not mocks.
"""
def _register_and_login(client, email="analytics@prometheus.ai"):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Analytics Tester", "password": "supersecret123"},
    )
    login = client.post(
        "/api/v1/auth/login", data={"username": email, "password": "supersecret123"}
    )
    return login.json()["access_token"]


def test_overview_with_no_missions_is_all_zeroes(client, patched_orchestration_session):
    token = _register_and_login(client)
    response = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["total_missions"] == 0
    assert body["missions_by_status"] == []
    assert body["avg_mission_duration_seconds"] is None
    assert body["total_tasks_completed"] == 0
    assert body["agent_role_performance"] == []


def test_overview_reflects_a_completed_mission(client, patched_orchestration_session, db_session):
    token = _register_and_login(client, email="analytics2@prometheus.ai")

    client.post(
        "/api/v1/missions",
        headers={"Authorization": f"Bearer {token}"},
        json={"objective": "Design a customer onboarding email sequence"},
    )

    response = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()

    assert body["total_missions"] == 1
    assert {"status": "completed", "count": 1} in body["missions_by_status"]
    assert body["avg_mission_duration_seconds"] is not None
    assert body["avg_mission_duration_seconds"] >= 0
    assert body["total_tasks_completed"] >= 1
    assert body["total_artifacts_created"] >= 1
    assert body["total_memory_entries"] >= 1

    roles = {r["role"] for r in body["agent_role_performance"]}
    assert "worker" in roles


def test_analytics_requires_auth(client):
    response = client.get("/api/v1/analytics/overview")
    assert response.status_code == 401
