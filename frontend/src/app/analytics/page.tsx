"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { AnalyticsOverview, User } from "@/types";

const STATUS_COLORS: Record<string, string> = {
  completed: "bg-success",
  failed: "bg-danger",
  pending: "bg-mist-400",
  planning: "bg-signal",
  organizing: "bg-signal",
  executing: "bg-signal",
  reviewing: "bg-ember",
};

export default function AnalyticsPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    Promise.all([api.me(), api.getAnalyticsOverview()])
      .then(([userData, analyticsData]) => {
        setUser(userData);
        setData(analyticsData);
      })
      .catch(() => {
        clearTokens();
        router.replace("/login");
      })
      .finally(() => setLoading(false));
  }, [router]);

  if (loading || !data) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <span className="font-mono text-sm text-mist-400">Loading analytics…</span>
      </main>
    );
  }

  const maxStatusCount = Math.max(1, ...data.missions_by_status.map((s) => s.count));
  const taskTotal = data.total_tasks_completed + data.total_tasks_failed;
  const overallSuccessRate = taskTotal > 0 ? data.total_tasks_completed / taskTotal : null;

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="px-8 py-8">
          <div className="mb-6">
            <h1 className="font-display text-2xl font-medium text-mist-100">Analytics</h1>
            <p className="mt-1 text-sm text-mist-400">Aggregate performance across all your missions.</p>
          </div>

          <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
            <StatCard label="Total missions" value={String(data.total_missions)} />
            <StatCard
              label="Avg. duration"
              value={data.avg_mission_duration_seconds != null ? formatDuration(data.avg_mission_duration_seconds) : "—"}
            />
            <StatCard label="Tasks completed" value={String(data.total_tasks_completed)} />
            <StatCard
              label="Task success rate"
              value={overallSuccessRate != null ? `${(overallSuccessRate * 100).toFixed(0)}%` : "—"}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <Card>
              <p className="font-mono text-xs uppercase tracking-wider text-mist-400">Missions by status</p>
              <div className="mt-4 flex flex-col gap-3">
                {data.missions_by_status.length === 0 ? (
                  <p className="text-sm text-mist-400">No missions yet.</p>
                ) : (
                  data.missions_by_status.map((s) => (
                    <div key={s.status}>
                      <div className="mb-1 flex justify-between text-xs">
                        <span className="capitalize text-mist-300">{s.status}</span>
                        <span className="font-mono text-mist-400">{s.count}</span>
                      </div>
                      <div className="h-2 rounded-full bg-ink-700">
                        <div
                          className={`h-2 rounded-full ${STATUS_COLORS[s.status] ?? "bg-mist-400"}`}
                          style={{ width: `${(s.count / maxStatusCount) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>

            <Card>
              <p className="font-mono text-xs uppercase tracking-wider text-mist-400">
                Agent performance by role
              </p>
              <p className="mt-1 text-xs text-mist-400">
                Agents are created fresh per mission, so this is aggregate performance by role
                across all missions — not an individual agent&apos;s history.
              </p>
              <div className="mt-4 flex flex-col gap-3">
                {data.agent_role_performance.length === 0 ? (
                  <p className="text-sm text-mist-400">No completed tasks yet.</p>
                ) : (
                  data.agent_role_performance.map((r) => (
                    <div key={r.role} className="flex items-center justify-between">
                      <span className="font-mono text-xs capitalize text-mist-300">{r.role}</span>
                      <div className="flex items-center gap-3">
                        <span className="text-xs text-mist-400">
                          {r.tasks_completed} completed · {r.tasks_failed} failed
                        </span>
                        <span className="rounded-full border border-signal/40 px-2 py-0.5 font-mono text-[11px] text-signal-glow">
                          {(r.success_rate * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4">
            <StatCard label="Artifacts created" value={String(data.total_artifacts_created)} />
            <StatCard label="Memory entries recorded" value={String(data.total_memory_entries)} />
          </div>
        </main>
      </div>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <Card>
      <p className="font-mono text-xs uppercase tracking-wider text-mist-400">{label}</p>
      <p className="mt-2 font-display text-xl font-medium text-mist-100">{value}</p>
    </Card>
  );
}

function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds.toFixed(0)}s`;
  const minutes = seconds / 60;
  if (minutes < 60) return `${minutes.toFixed(1)}m`;
  return `${(minutes / 60).toFixed(1)}h`;
}
