"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { DepartmentSummary, MissionDetail, User } from "@/types";

interface DeptWithMission extends DepartmentSummary {
  missionId: string;
  missionTitle: string;
}

export default function OrganizationPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [missions, setMissions] = useState<MissionDetail[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }

    async function load() {
      try {
        const userData = await api.me();
        setUser(userData);
        const missionList = await api.listMissions();
        const details = await Promise.all(missionList.map((m) => api.getMission(m.id).catch(() => null)));
        setMissions(details.filter((d): d is MissionDetail => d !== null));
      } catch {
        clearTokens();
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [router]);

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <span className="font-mono text-sm text-mist-400">Loading organization structure…</span>
      </main>
    );
  }

  const allDepartments: DeptWithMission[] = missions.flatMap((m) =>
    m.departments.map((d) => ({
      ...d,
      missionId: m.id,
      missionTitle: m.title || m.objective,
    }))
  );

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="px-8 py-8">
          <div className="mb-6 flex items-start justify-between">
            <div>
              <h1 className="font-display text-2xl font-medium text-mist-100">Enterprise Organization</h1>
              <p className="mt-1 text-sm text-mist-400">
                Active & completed departments created dynamically by the Organization Builder across all missions.
              </p>
            </div>
            <div className="rounded-full border border-signal/40 bg-signal/10 px-3 py-1 font-mono text-xs text-signal-glow">
              {allDepartments.length} Departments Active
            </div>
          </div>

          {allDepartments.length === 0 ? (
            <Card className="text-center py-12">
              <p className="text-sm text-mist-300">No departments constructed yet — create a mission to trigger Organization Builder.</p>
              <Link href="/missions/new" className="mt-4 inline-block">
                <span className="text-xs text-signal-glow font-medium hover:underline">+ Start New Mission</span>
              </Link>
            </Card>
          ) : (
            <div className="flex flex-col gap-6">
              {missions.map((m) => {
                if (m.departments.length === 0) return null;
                return (
                  <Card key={m.id} className="border-ink-700">
                    <div className="mb-4 flex items-center justify-between border-b border-ink-700 pb-3">
                      <div>
                        <span className="font-mono text-[11px] uppercase tracking-wider text-mist-400">Mission</span>
                        <h2 className="font-display text-lg font-medium text-mist-100">{m.title || m.objective}</h2>
                      </div>
                      <Link href={`/missions/${m.id}`}>
                        <span className="font-mono text-xs text-signal-glow hover:underline">View Mission →</span>
                      </Link>
                    </div>

                    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                      {m.departments.map((dept) => {
                        const deptAgents = m.agents.filter((a) => a.department_id === dept.id);
                        const deptTasks = m.tasks.filter((t) => t.department_id === dept.id);
                        return (
                          <div key={dept.id} className="rounded-md border border-ink-600 bg-ink-900/60 p-4">
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <h3 className="font-display text-sm font-medium text-mist-100">{dept.name}</h3>
                                <p className="mt-1 text-xs text-mist-400">{dept.purpose}</p>
                              </div>
                              <StatusBadge status={dept.status} />
                            </div>

                            {deptAgents.length > 0 && (
                              <div className="mt-3 flex flex-wrap gap-1.5 border-t border-ink-700/60 pt-2.5">
                                {deptAgents.map((agent) => (
                                  <span
                                    key={agent.id}
                                    className="rounded-full border border-ink-600 px-2 py-0.5 font-mono text-[10px] text-mist-300"
                                    title={agent.responsibilities}
                                  >
                                    {agent.title} ({agent.role})
                                  </span>
                                ))}
                              </div>
                            )}

                            {deptTasks.length > 0 && (
                              <div className="mt-3 text-xs text-mist-400">
                                <span className="font-mono text-[10px] uppercase">Tasks: </span>
                                {deptTasks.map((t) => t.title).join(", ")}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
