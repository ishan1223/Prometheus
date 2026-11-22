"""
Aggregate stats scoped to the current user's own missions — this is a
per-user platform, so analytics shouldn't leak counts from other users'
missions.

Mission duration is computed in Python from created_at/updated_at pairs
rather than via SQL date arithmetic: Postgres and SQLite disagree on how
to subtract timestamps (Postgres gives an interval; SQLite needs
julianday() gymnastics), and that's exactly the kind of dialect trap
that passes against the SQLite test suite and breaks silently against
real Postgres. Given this queries one user's own missions, not millions
of rows, Python-side aggregation is simple and safely portable.
"""
import uuid
from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.artifact import Artifact
from app.models.memory_entry import MemoryEntry
from app.models.mission import Mission, MissionStatus
from app.models.task import Task, TaskStatus
from app.schemas.analytics import AgentRolePerformance, AnalyticsOverview, MissionStatusBreakdown

_TERMINAL_STATUSES = (MissionStatus.COMPLETED, MissionStatus.FAILED)


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def overview(self, owner_id: uuid.UUID) -> AnalyticsOverview:
        missions = list(self.db.scalars(select(Mission).where(Mission.owner_id == owner_id)))
        mission_ids = [m.id for m in missions]

        status_counts: dict[str, int] = defaultdict(int)
        durations: list[float] = []
        for m in missions:
            status_counts[m.status.value] += 1
            if m.status in _TERMINAL_STATUSES:
                durations.append((m.updated_at - m.created_at).total_seconds())

        avg_duration = sum(durations) / len(durations) if durations else None

        tasks_completed = 0
        tasks_failed = 0
        role_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"completed": 0, "failed": 0})

        if mission_ids:
            task_rows = self.db.execute(
                select(Task.status, Agent.role)
                .join(Agent, Task.agent_id == Agent.id, isouter=True)
                .where(Task.mission_id.in_(mission_ids))
            ).all()

            for task_status, agent_role in task_rows:
                role_label = agent_role.value if agent_role else "unassigned"
                if task_status == TaskStatus.COMPLETED:
                    tasks_completed += 1
                    role_stats[role_label]["completed"] += 1
                elif task_status == TaskStatus.FAILED:
                    tasks_failed += 1
                    role_stats[role_label]["failed"] += 1

            total_artifacts = self.db.scalar(
                select(func.count()).select_from(Artifact).where(Artifact.mission_id.in_(mission_ids))
            ) or 0
            total_memory_entries = self.db.scalar(
                select(func.count())
                .select_from(MemoryEntry)
                .where(MemoryEntry.source_mission_id.in_(mission_ids))
            ) or 0
        else:
            total_artifacts = 0
            total_memory_entries = 0

        agent_role_performance = [
            AgentRolePerformance(
                role=role,
                tasks_completed=stats["completed"],
                tasks_failed=stats["failed"],
                success_rate=(
                    stats["completed"] / (stats["completed"] + stats["failed"])
                    if (stats["completed"] + stats["failed"]) > 0
                    else 0.0
                ),
            )
            for role, stats in sorted(role_stats.items())
        ]

        return AnalyticsOverview(
            total_missions=len(missions),
            missions_by_status=[
                MissionStatusBreakdown(status=s, count=c) for s, c in sorted(status_counts.items())
            ],
            avg_mission_duration_seconds=avg_duration,
            total_tasks_completed=tasks_completed,
            total_tasks_failed=tasks_failed,
            total_artifacts_created=total_artifacts,
            total_memory_entries=total_memory_entries,
            agent_role_performance=agent_role_performance,
        )
