def _register(client, email="scientist@prometheus.ai", password="supersecret123"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Ada Lovelace", "password": password},
    )


def test_register_creates_user(client):
    response = _register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "scientist@prometheus.ai"
    assert "hashed_password" not in body
    assert body["role"] == "operator"


def test_register_rejects_duplicate_email(client):
    _register(client)
    response = _register(client)
    assert response.status_code == 409


def test_login_returns_token_pair(client):
    _register(client)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "scientist@prometheus.ai", "password": "supersecret123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


def test_login_rejects_wrong_password(client):
    _register(client)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "scientist@prometheus.ai", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401


def test_me_returns_current_user(client):
    _register(client)
    login = client.post(
        "/api/v1/auth/login",
        data={"username": "scientist@prometheus.ai", "password": "supersecret123"},
    )
    token = login.json()["access_token"]
    response = client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "scientist@prometheus.ai"


def test_role_column_binds_lowercase_enum_values():
    """
    Regression test for a real bug: SQLAlchemy's Enum column type binds
    using the Python enum member's *name* by default (e.g. "OPERATOR"),
    but the Postgres native enum type created by the Alembic migration
    only accepts the lowercase *value* ("operator"). SQLite doesn't
    enforce a real enum type, so this mismatch passed every test here
    silently while failing every registration against real Postgres.
    `values_callable` on the column type is what fixes it — this test
    asserts that fix stays in place.
    """
    from app.models.user import User, UserRole

    column_type = User.__table__.c.role.type
    bound_values = column_type.values_callable(UserRole)
    assert bound_values == ["admin", "operator", "viewer"]
    assert all(v == v.lower() for v in bound_values), (
        "Enum column must bind lowercase values to match the Postgres "
        "enum type created by the migration."
    )


def test_refresh_returns_new_access_token(client):
    _register(client)
    login = client.post(
        "/api/v1/auth/login",
        data={"username": "scientist@prometheus.ai", "password": "supersecret123"},
    )
    refresh_token = login.json()["refresh_token"]
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()
