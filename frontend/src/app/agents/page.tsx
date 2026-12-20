"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { AgentSummary, MissionDetail, User } from "@/types";

interface AgentWithMission extends AgentSummary {
  missionId: string;
  missionTitle: string;
}

export default function AgentsPage() {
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
        <span className="font-mono text-sm text-mist-400">Loading agent workforce…</span>
      </main>
    );
  }

  const allAgents: AgentWithMission[] = missions.flatMap((m) =>
    m.agents.map((a) => ({
      ...a,
      missionId: m.id,
      missionTitle: m.title || m.objective,
    }))
  );

  const boardAgents = allAgents.filter((a) => a.role === "board");
  const managerAgents = allAgents.filter((a) => a.role === "manager");
  const workerAgents = allAgents.filter((a) => a.role === "worker");
  const reviewerAgents = allAgents.filter((a) => a.role === "reviewer");

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="px-8 py-8">
          <div className="mb-6 flex items-start justify-between">
            <div>
              <h1 className="font-display text-2xl font-medium text-mist-100">Agent Workforce</h1>
              <p className="mt-1 text-sm text-mist-400">
                Cognitive agents assigned across Executive Board strategy, Department Management, Task Execution, and Review.
              </p>
            </div>
            <div className="rounded-full border border-signal/40 bg-signal/10 px-3 py-1 font-mono text-xs text-signal-glow">
              {allAgents.length} Agents Deployed
            </div>
          </div>

          {allAgents.length === 0 ? (
            <Card className="text-center py-12">
              <p className="text-sm text-mist-300">No agents deployed yet — create a mission to assemble the organization.</p>
              <Link href="/missions/new" className="mt-4 inline-block">
                <span className="text-xs text-signal-glow font-medium hover:underline">+ Start New Mission</span>
              </Link>
            </Card>
          ) : (
            <div className="flex flex-col gap-6">
              <AgentGroupSection title="Executive Board" agents={boardAgents} badgeColor="border-signal/40 text-signal-glow" />
              <AgentGroupSection title="Department Managers" agents={managerAgents} badgeColor="border-mist-300/40 text-mist-200" />
              <AgentGroupSection title="Worker Specialists" agents={workerAgents} badgeColor="border-ink-500 text-mist-300" />
              <AgentGroupSection title="Reviewers" agents={reviewerAgents} badgeColor="border-success/40 text-success" />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

function AgentGroupSection({
  title,
  agents,
  badgeColor,
}: {
  title: string;
  agents: AgentWithMission[];
  badgeColor: string;
}) {
  if (agents.length === 0) return null;

  return (
    <Card>
      <div className="mb-4 flex items-center justify-between border-b border-ink-700 pb-3">
        <h2 className="font-display text-base font-medium text-mist-100">{title}</h2>
        <span className="font-mono text-xs text-mist-400">{agents.length} agents</span>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
        {agents.map((agent) => (
          <div key={agent.id} className="rounded-md border border-ink-600 bg-ink-900/60 p-3.5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between gap-2">
                <p className="font-display text-sm font-medium text-mist-100">{agent.title}</p>
                <span className={`rounded-full border px-2 py-0.5 font-mono text-[10px] capitalize ${badgeColor}`}>
                  {agent.status}
                </span>
              </div>
              <p className="mt-1 text-xs text-mist-400 leading-normal">{agent.responsibilities}</p>
            </div>

            <div className="mt-3 border-t border-ink-700/60 pt-2 flex items-center justify-between text-[11px]">
              <span className="font-mono text-mist-400 truncate max-w-[150px]">{agent.missionTitle}</span>
              <Link href={`/missions/${agent.missionId}`}>
                <span className="text-signal-glow hover:underline">Mission →</span>
              </Link>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}
