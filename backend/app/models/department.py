import enum
import uuid

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TimestampedModel


class DepartmentStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    REVIEWING = "reviewing"
    COMPLETED = "completed"


class Department(TimestampedModel):
    __tablename__ = "departments"

    mission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DepartmentStatus] = mapped_column(
        SAEnum(
            DepartmentStatus,
            name="department_status",
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        default=DepartmentStatus.PENDING,
        nullable=False,
    )
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    mission: Mapped["Mission"] = relationship(back_populates="departments")
    agents: Mapped[list["Agent"]] = relationship(back_populates="department")
    tasks: Mapped[list["Task"]] = relationship(back_populates="department")
