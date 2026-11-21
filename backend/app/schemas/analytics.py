from pydantic import BaseModel


class MissionStatusBreakdown(BaseModel):
    status: str
    count: int


class AgentRolePerformance(BaseModel):
    """
    Aggregate task completion stats grouped by agent role/title pattern
    across ALL missions — not per-individual-agent history, since agents
    are created fresh per mission rather than persisting across them.
    """
    role: str
    tasks_completed: int
    tasks_failed: int
    success_rate: float


class AnalyticsOverview(BaseModel):
    total_missions: int
    missions_by_status: list[MissionStatusBreakdown]
    avg_mission_duration_seconds: float | None
    total_tasks_completed: int
    total_tasks_failed: int
    total_artifacts_created: int
    total_memory_entries: int
    agent_role_performance: list[AgentRolePerformance]
