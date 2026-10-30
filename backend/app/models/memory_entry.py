"""
Organizational memory entries recorded during mission reflection and
retrieved when planning subsequent missions.
"""
import enum
import uuid

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TimestampedModel


class MemoryKind(str, enum.Enum):
    LESSON = "lesson"
    BEST_PRACTICE = "best_practice"


class MemoryEntry(TimestampedModel):
    __tablename__ = "memory_entries"

    # Nullable + ON DELETE SET NULL: a lesson learned from a mission should
    # outlive that mission's own record — deleting a mission shouldn't erase
    # what the organization learned from it.
    source_mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("missions.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[MemoryKind] = mapped_column(
        SAEnum(
            MemoryKind,
            name="memory_kind",
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        default=MemoryKind.LESSON,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    source_mission: Mapped["Mission | None"] = relationship()
