import enum
import uuid

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TimestampedModel


class AgentRole(str, enum.Enum):
    BOARD = "board"
    MANAGER = "manager"
    WORKER = "worker"
    REVIEWER = "reviewer"


class AgentStatus(str, enum.Enum):
    IDLE = "idle"
    WORKING = "working"
    BLOCKED = "blocked"
    DONE = "done"


class Agent(TimestampedModel):
    """
    Every AI participant in a mission's organization — board members,
    department managers, workers, reviewers — is a row here. `title` is
    the human-readable role name (e.g. "CEO", "Backend Engineer");
    `role` is the structural category used for orchestration logic.
    """

    __tablename__ = "agents"

    mission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("departments.id", ondelete="CASCADE"), nullable=True
    )
    role: Mapped[AgentRole] = mapped_column(
        SAEnum(
            AgentRole,
            name="agent_role",
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    responsibilities: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AgentStatus] = mapped_column(
        SAEnum(
            AgentStatus,
            name="agent_status",
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        default=AgentStatus.IDLE,
        nullable=False,
    )

    mission: Mapped["Mission"] = relationship(back_populates="agents")
    department: Mapped["Department | None"] = relationship(back_populates="agents")
    tasks: Mapped[list["Task"]] = relationship(back_populates="agent")
