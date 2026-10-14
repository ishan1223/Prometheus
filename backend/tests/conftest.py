"""
Test fixtures.

Uses an in-memory SQLite database instead of Postgres so the suite runs
anywhere with zero external services — fast feedback locally and in CI.
Enum + UUID types behave slightly differently on SQLite, so models are
kept portable (standard SQLAlchemy types) specifically to make this work.
"""
import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-do-not-use-in-production")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("LLM_PROVIDER", "simulated")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.db.base import Base
from app.main import app
from app.models import Agent, Artifact, Department, MemoryEntry, Mission, Task, User  # noqa: F401 — registers all tables on Base.metadata


@pytest.fixture()
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def patched_orchestration_session(test_engine, monkeypatch):
    """Point the orchestration pipeline's background session at the same
    in-memory DB the test client uses, instead of the real global engine.

    Necessary because run_mission_pipeline opens its own SessionLocal()
    (it runs as a background task after the request-scoped session is
    closed) — bound by default to the real global engine, a separate,
    empty in-memory SQLite database from the one `client` uses. Shared
    here (rather than defined per test module) since multiple test files
    exercise the mission pipeline end-to-end.
    """
    from sqlalchemy.orm import sessionmaker as _sessionmaker

    import app.services.orchestration_service as orchestration_service

    test_session_local = _sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    monkeypatch.setattr(orchestration_service, "SessionLocal", test_session_local)
    return test_session_local
