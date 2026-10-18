"""phase 2: missions, departments, agents, tasks

Revision ID: 20260101_000002
Revises: 20260101_000001
Create Date: 2026-01-01 00:00:02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260101_000002"
down_revision: Union[str, None] = "20260101_000001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_MISSION_STATUS_VALUES = ("pending", "planning", "organizing", "executing", "reviewing", "completed", "failed")
_DEPARTMENT_STATUS_VALUES = ("pending", "active", "reviewing", "completed")
_AGENT_ROLE_VALUES = ("board", "manager", "worker", "reviewer")
_AGENT_STATUS_VALUES = ("idle", "working", "blocked", "done")
_TASK_STATUS_VALUES = ("pending", "in_progress", "completed", "failed")


def upgrade() -> None:
    bind = op.get_bind()

    # Create each native enum type explicitly first (checkfirst=True makes this
    # idempotent). Columns below reference the SAME labels with create_type=False
    # so op.create_table doesn't also try to (re-)create the type — that double
    # creation is exactly what caused a DuplicateObject error the first time
    # this migration was tested against real Postgres.
    postgresql.ENUM(*_MISSION_STATUS_VALUES, name="mission_status").create(bind, checkfirst=True)
    postgresql.ENUM(*_DEPARTMENT_STATUS_VALUES, name="department_status").create(bind, checkfirst=True)
    postgresql.ENUM(*_AGENT_ROLE_VALUES, name="agent_role").create(bind, checkfirst=True)
    postgresql.ENUM(*_AGENT_STATUS_VALUES, name="agent_status").create(bind, checkfirst=True)
    postgresql.ENUM(*_TASK_STATUS_VALUES, name="task_status").create(bind, checkfirst=True)

    mission_status_col = postgresql.ENUM(*_MISSION_STATUS_VALUES, name="mission_status", create_type=False)
    department_status_col = postgresql.ENUM(*_DEPARTMENT_STATUS_VALUES, name="department_status", create_type=False)
    agent_role_col = postgresql.ENUM(*_AGENT_ROLE_VALUES, name="agent_role", create_type=False)
    agent_status_col = postgresql.ENUM(*_AGENT_STATUS_VALUES, name="agent_status", create_type=False)
    task_status_col = postgresql.ENUM(*_TASK_STATUS_VALUES, name="task_status", create_type=False)

    op.create_table(
        "missions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("owner_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("status", mission_status_col, nullable=False, server_default="pending"),
        sa.Column("strategy_note", sa.Text(), nullable=True),
        sa.Column("execution_plan", sa.JSON(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_missions_owner_id", "missions", ["owner_id"])

    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("mission_id", sa.Uuid(as_uuid=True), sa.ForeignKey("missions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("status", department_status_col, nullable=False, server_default="pending"),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_departments_mission_id", "departments", ["mission_id"])

    op.create_table(
        "agents",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("mission_id", sa.Uuid(as_uuid=True), sa.ForeignKey("missions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(as_uuid=True), sa.ForeignKey("departments.id", ondelete="CASCADE"), nullable=True),
        sa.Column("role", agent_role_col, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("responsibilities", sa.Text(), nullable=False),
        sa.Column("status", agent_status_col, nullable=False, server_default="idle"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agents_mission_id", "agents", ["mission_id"])
    op.create_index("ix_agents_department_id", "agents", ["department_id"])

    op.create_table(
        "tasks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("mission_id", sa.Uuid(as_uuid=True), sa.ForeignKey("missions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(as_uuid=True), sa.ForeignKey("departments.id", ondelete="CASCADE"), nullable=True),
        sa.Column("agent_id", sa.Uuid(as_uuid=True), sa.ForeignKey("agents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", task_status_col, nullable=False, server_default="pending"),
        sa.Column("result", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_tasks_mission_id", "tasks", ["mission_id"])
    op.create_index("ix_tasks_department_id", "tasks", ["department_id"])
    op.create_index("ix_tasks_agent_id", "tasks", ["agent_id"])


def downgrade() -> None:
    op.drop_table("tasks")
    op.drop_table("agents")
    op.drop_table("departments")
    op.drop_table("missions")
    bind = op.get_bind()
    for values, name in (
        (_TASK_STATUS_VALUES, "task_status"),
        (_AGENT_STATUS_VALUES, "agent_status"),
        (_AGENT_ROLE_VALUES, "agent_role"),
        (_DEPARTMENT_STATUS_VALUES, "department_status"),
        (_MISSION_STATUS_VALUES, "mission_status"),
    ):
        postgresql.ENUM(*values, name=name).drop(bind, checkfirst=True)
