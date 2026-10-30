"""phase 3: organizational memory

Revision ID: 20260101_000003
Revises: 20260101_000002
Create Date: 2026-01-01 00:00:03
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260101_000003"
down_revision: Union[str, None] = "20260101_000002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_MEMORY_KIND_VALUES = ("lesson", "best_practice")


def upgrade() -> None:
    bind = op.get_bind()

    # Same create-then-reference-with-create_type=False pattern as the
    # phase 2 migration — creating the type inline via op.create_table's
    # column definition double-creates it and fails against real Postgres.
    postgresql.ENUM(*_MEMORY_KIND_VALUES, name="memory_kind").create(bind, checkfirst=True)
    memory_kind_col = postgresql.ENUM(*_MEMORY_KIND_VALUES, name="memory_kind", create_type=False)

    op.create_table(
        "memory_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "source_mission_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("missions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("kind", memory_kind_col, nullable=False, server_default="lesson"),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_memory_entries_source_mission_id", "memory_entries", ["source_mission_id"])


def downgrade() -> None:
    op.drop_table("memory_entries")
    postgresql.ENUM(*_MEMORY_KIND_VALUES, name="memory_kind").drop(op.get_bind(), checkfirst=True)
