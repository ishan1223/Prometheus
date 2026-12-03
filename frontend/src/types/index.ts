export type UserRole = "admin" | "operator" | "viewer";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface ApiErrorBody {
  detail: string;
}

export type MissionStatus =
  | "pending"
  | "planning"
  | "organizing"
  | "executing"
  | "reviewing"
  | "completed"
  | "failed";

export type DepartmentStatus = "pending" | "active" | "reviewing" | "completed";
export type AgentRole = "board" | "manager" | "worker" | "reviewer";
export type AgentStatus = "idle" | "working" | "blocked" | "done";
export type TaskStatus = "pending" | "in_progress" | "completed" | "failed";

export interface AgentSummary {
  id: string;
  department_id: string | null;
  role: AgentRole;
  title: string;
  responsibilities: string;
  status: AgentStatus;
  created_at: string;
}

export interface TaskSummary {
  id: string;
  department_id: string | null;
  agent_id: string | null;
  title: string;
  description: string;
  sequence: number;
  status: TaskStatus;
  result: string | null;
  created_at: string;
  updated_at: string;
}

export interface DepartmentSummary {
  id: string;
  name: string;
  purpose: string;
  status: DepartmentStatus;
  review_note: string | null;
  created_at: string;
}

export interface Mission {
  id: string;
  title: string | null;
  objective: string;
  status: MissionStatus;
  strategy_note: string | null;
  summary: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface MissionDetail extends Mission {
  departments: DepartmentSummary[];
  agents: AgentSummary[];
  tasks: TaskSummary[];
  artifacts: Artifact[];
}

export type MemoryKind = "lesson" | "best_practice";

export interface MemoryEntry {
  id: string;
  source_mission_id: string | null;
  kind: MemoryKind;
  title: string;
  content: string;
  created_at: string;
}

export interface MemoryEntryWithScore extends MemoryEntry {
  relevance: number;
}

export interface Artifact {
  id: string;
  task_id: string | null;
  filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface MissionStatusBreakdown {
  status: string;
  count: number;
}

export interface AgentRolePerformance {
  role: string;
  tasks_completed: number;
  tasks_failed: number;
  success_rate: number;
}

export interface AnalyticsOverview {
  total_missions: number;
  missions_by_status: MissionStatusBreakdown[];
  avg_mission_duration_seconds: number | null;
  total_tasks_completed: number;
  total_tasks_failed: number;
  total_artifacts_created: number;
  total_memory_entries: number;
  agent_role_performance: AgentRolePerformance[];
}
