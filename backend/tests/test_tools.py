"""
Tests for the Tool Layer. WebFetchTool's SSRF guard is the highest-
stakes piece here — it's the one tool that reaches outside Prometheus's
own infrastructure, so its refusal logic is tested directly rather than
just trusted.
"""
import pytest

from app.models.artifact import Artifact
from app.services.tools.artifact_tool import ArtifactTool
from app.services.tools.web_fetch_tool import _is_safe_public_url


def test_artifact_tool_persists_content(db_session):
    import uuid

    tool = ArtifactTool(db_session)
    mission_id = uuid.uuid4()

    # Not a real FK-valid mission in this unit test — fine, SQLite doesn't
    # enforce the foreign key by default and we're only testing the tool's
    # own logic (sanitization, size capping, row creation), not referential
    # integrity, which is Postgres's job and already covered by migration
    # verification against a real database.
    import asyncio

    result = asyncio.get_event_loop().run_until_complete(
        tool.run(
            mission_id=mission_id,
            task_id=None,
            filename="../../etc/passwd",
            content="hello world",
            content_type="text/plain",
        )
    )
    assert result.success
    saved = db_session.query(Artifact).first()
    assert saved is not None
    # Path traversal characters must be stripped from the filename.
    assert ".." not in saved.filename
    assert "/" not in saved.filename
    assert saved.content == "hello world"
    assert saved.size_bytes == len(b"hello world")


def test_artifact_tool_caps_oversized_content(db_session):
    import asyncio
    import uuid

    from app.models.artifact import MAX_ARTIFACT_CONTENT_BYTES

    tool = ArtifactTool(db_session)
    huge_content = "x" * (MAX_ARTIFACT_CONTENT_BYTES + 5000)

    asyncio.get_event_loop().run_until_complete(
        tool.run(mission_id=uuid.uuid4(), task_id=None, filename="big.txt", content=huge_content)
    )
    saved = db_session.query(Artifact).first()
    assert saved.size_bytes <= MAX_ARTIFACT_CONTENT_BYTES


@pytest.mark.parametrize(
    "url,should_be_safe",
    [
        ("https://example.com/page", True),
        ("http://localhost:8000/api/v1/health", False),
        ("http://127.0.0.1/", False),
        ("http://169.254.169.254/latest/meta-data/", False),  # cloud metadata endpoint
        ("http://10.0.0.5/internal", False),
        ("http://192.168.1.1/", False),
        ("ftp://example.com/file", False),
        ("file:///etc/passwd", False),
    ],
)
def test_web_fetch_ssrf_guard(url, should_be_safe):
    is_safe, _reason = _is_safe_public_url(url)
    assert is_safe == should_be_safe
