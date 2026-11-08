"""
A real, downloadable deliverable a task produced — a document, a config
file, a code snippet — as opposed to the free-text `result` on Task,
which is more like a status note. This is the Tool Layer's Filesystem
tool made concrete: content lives in Postgres (not on disk), so it
survives container restarts with no volume to manage and has zero
path-traversal surface, since there's no real filesystem path at all.
"""
import uuid

from sqlalchemy import ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TimestampedModel

MAX_ARTIFACT_CONTENT_BYTES = 100_000  # 100KB — generous for text deliverables, caps abuse


class Artifact(TimestampedModel):
    __tablename__ = "artifacts"

    mission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), default="text/plain", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    mission: Mapped["Mission"] = relationship(back_populates="artifacts")
    task: Mapped["Task | None"] = relationship()
