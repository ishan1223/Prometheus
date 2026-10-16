"""
Mission model. Owns departments, agents, and tasks via cascading deletes.
"""
import enum
import uuid

from sqlalchemy import ForeignKey, JSON, String, Text, Uuid
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TimestampedModel


class MissionStatus(str, enum.Enum):
    PENDING = "pending"
    PLANNING = "planning"
    ORGANIZING = "organizing"
    EXECUTING = "executing"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    FAILED = "failed"


class Mission(TimestampedModel):
    __tablename__ = "missions"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[MissionStatus] = mapped_column(
        SAEnum(
            MissionStatus,
            name="mission_status",
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        default=MissionStatus.PENDING,
        nullable=False,
    )
    strategy_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    departments: Mapped[list["Department"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    agents: Mapped[list["Agent"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="mission", cascade="all, delete-orphan")
