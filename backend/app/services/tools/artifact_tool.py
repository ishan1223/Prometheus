"""
Persists a real deliverable a worker agent produced. This is the
concrete, safe form of "Filesystem" from the original tool-layer spec:
content lives in Postgres, not on disk — no path to sanitize, no
volume to mount, nothing that survives or matters outside this
database row.
"""
import uuid

from sqlalchemy.orm import Session

from app.models.artifact import MAX_ARTIFACT_CONTENT_BYTES, Artifact
from app.services.tools.base import Tool, ToolResult


def _sanitize_filename(filename: str) -> str:
    # Strip any directory components first (handles both / and \ separators
    # regardless of platform) so path traversal has nothing left to work with.
    basename = filename.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(c for c in basename if c.isalnum() or c in "._- ")[:255]
    # Filtering alone isn't enough: "../.." survives character-filtering
    # (both '.' and no slashes remain) as "....", which is still a
    # traversal-shaped string once slashes are reintroduced elsewhere.
    # Collapse any run of 2+ dots to a single underscore to kill it outright.
    while ".." in cleaned:
        cleaned = cleaned.replace("..", "_")
    cleaned = cleaned.strip(" .")
    return cleaned or "artifact.txt"


class ArtifactTool(Tool):
    name = "create_artifact"
    description = (
        "Save a concrete deliverable (a document, config file, code snippet, or "
        "report) that the mission owner can download. Use this when the task's "
        "output IS a file, not just a status update."
    )

    def __init__(self, db: Session):
        self.db = db

    async def run(
        self,
        mission_id: uuid.UUID,
        task_id: uuid.UUID | None,
        filename: str,
        content: str,
        content_type: str = "text/plain",
    ) -> ToolResult:
        content = content[:MAX_ARTIFACT_CONTENT_BYTES]
        safe_filename = _sanitize_filename(filename)

        artifact = Artifact(
            mission_id=mission_id,
            task_id=task_id,
            filename=safe_filename,
            content_type=content_type,
            content=content,
            size_bytes=len(content.encode("utf-8")),
        )
        self.db.add(artifact)
        self.db.commit()
        self.db.refresh(artifact)

        return ToolResult(success=True, output=f"Saved artifact '{safe_filename}' ({artifact.size_bytes} bytes).")
