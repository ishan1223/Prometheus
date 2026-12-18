"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { OrgChart } from "@/components/mission/OrgChart";
import { api, missionWebSocketUrl } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { MissionDetail, User } from "@/types";

const ACTIVE_STATUSES = ["pending", "planning", "organizing", "executing", "reviewing"];
// WebSocket carries the fast path; this is just a resilience net in case
// the socket drops and doesn't reconnect (e.g. a flaky network) — long
// enough not to duplicate the socket's job, short enough nothing goes
// stale for more than a few seconds either way.
const FALLBACK_POLL_INTERVAL_MS = 6000;

export default function MissionDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const [user, setUser] = useState<User | null>(null);
  const [mission, setMission] = useState<MissionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [live, setLive] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }

    let cancelled = false;

    async function refetch() {
      try {
        const updated = await api.getMission(params.id);
        if (cancelled) return;
        setMission(updated);
        if (!ACTIVE_STATUSES.includes(updated.status)) {
          stopPolling();
          wsRef.current?.close();
        }
      } catch {
        stopPolling();
      }
    }

    function stopPolling() {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    }

    function connectWebSocket() {
      try {
        const ws = new WebSocket(missionWebSocketUrl(params.id));
        wsRef.current = ws;
        ws.onopen = () => setLive(true);
        ws.onclose = () => setLive(false);
        ws.onerror = () => setLive(false);
        ws.onmessage = () => refetch();
      } catch {
        setLive(false);
      }
    }

    async function load() {
      try {
        const [userData, missionData] = await Promise.all([api.me(), api.getMission(params.id)]);
        if (cancelled) return;
        setUser(userData);
        setMission(missionData);
        setLoading(false);

        if (ACTIVE_STATUSES.includes(missionData.status)) {
          connectWebSocket();
          pollRef.current = setInterval(refetch, FALLBACK_POLL_INTERVAL_MS);
        }
      } catch {
        if (!cancelled) {
          clearTokens();
          router.replace("/login");
        }
      }
    }

    load();
    return () => {
      cancelled = true;
      if (pollRef.current) clearInterval(pollRef.current);
      wsRef.current?.close();
    };
  }, [params.id, router]);

  if (loading || !mission) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <span className="font-mono text-sm text-mist-400">Loading mission…</span>
      </main>
    );
  }

  const boardAgents = mission.agents.filter((a) => a.role === "board");

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="px-8 py-8">
          <div className="mb-6 flex items-start justify-between gap-4">
            <div>
              <h1 className="font-display text-2xl font-medium text-mist-100">
                {mission.title || mission.objective}
              </h1>
              <p className="mt-1 max-w-2xl text-sm text-mist-400">{mission.objective}</p>
            </div>
            <div className="flex items-center gap-3">
              {live && (
                <span className="flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-success">
                  <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-success" />
                  Live
                </span>
              )}
              <StatusBadge status={mission.status} />
            </div>
          </div>

          {mission.error_message && (
            <Card className="mb-6 border-danger/40 bg-danger/5">
              <p className="text-sm text-danger">{mission.error_message}</p>
            </Card>
          )}

          {mission.strategy_note && (
            <Card className="mb-6">
              <p className="font-mono text-xs uppercase tracking-wider text-mist-400">Executive Board</p>
              <p className="mt-2 text-sm text-mist-200">{mission.strategy_note}</p>
              {boardAgents.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {boardAgents.map((agent) => (
                    <span
                      key={agent.id}
                      className="rounded-full border border-ink-600 px-2.5 py-1 font-mono text-[11px] text-mist-300"
                    >
                      {agent.title}
                    </span>
                  ))}
                </div>
              )}
            </Card>
          )}

          {mission.summary && (
            <Card className="mb-6 border-success/30 bg-success/5">
              <p className="font-mono text-xs uppercase tracking-wider text-mist-400">Reflection</p>
              <p className="mt-2 text-sm text-mist-200">{mission.summary}</p>
            </Card>
          )}

          {mission.artifacts.length > 0 && (
            <Card className="mb-6">
              <p className="font-mono text-xs uppercase tracking-wider text-mist-400">Deliverables</p>
              <div className="mt-3 flex flex-col gap-2">
                {mission.artifacts.map((artifact) => (
                  <div
                    key={artifact.id}
                    className="flex items-center justify-between gap-4 rounded-md border border-ink-600 px-3.5 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-mist-100">{artifact.filename}</p>
                      <p className="font-mono text-xs text-mist-400">
                        {artifact.content_type} · {(artifact.size_bytes / 1024).toFixed(1)} KB
                      </p>
                    </div>
                    <button
                      onClick={() => api.downloadArtifact(mission.id, artifact.id, artifact.filename)}
                      className="shrink-0 rounded-md border border-ink-600 px-3 py-1.5 text-xs font-medium text-mist-300 transition-colors hover:border-signal hover:text-signal-glow"
                    >
                      Download
                    </button>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {mission.departments.length > 0 && (
            <Card className="mb-6">
              <p className="mb-1 font-mono text-xs uppercase tracking-wider text-mist-400">Organization</p>
              <OrgChart boardAgents={boardAgents} departments={mission.departments} agents={mission.agents} />
            </Card>
          )}

          {mission.departments.length > 0 && (
            <div className="flex flex-col gap-4">
              {mission.departments.map((dept) => {
                const deptAgents = mission.agents.filter((a) => a.department_id === dept.id);
                const deptTasks = mission.tasks.filter((t) => t.department_id === dept.id);
                return (
                  <Card key={dept.id}>
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <h3 className="font-display text-base font-medium text-mist-100">{dept.name}</h3>
                        <p className="mt-1 text-sm text-mist-400">{dept.purpose}</p>
                      </div>
                      <StatusBadge status={dept.status} />
                    </div>

                    {deptAgents.length > 0 && (
                      <div className="mt-4 flex flex-wrap gap-2">
                        {deptAgents.map((agent) => (
                          <span
                            key={agent.id}
                            className="rounded-full border border-ink-600 px-2.5 py-1 font-mono text-[11px] text-mist-300"
                            title={agent.responsibilities}
                          >
                            {agent.title} · {agent.role}
                          </span>
                        ))}
                      </div>
                    )}

                    {deptTasks.length > 0 && (
                      <ul className="mt-4 flex flex-col gap-3 border-t border-ink-700 pt-4">
                        {deptTasks.map((task) => (
                          <li key={task.id} className="flex items-start justify-between gap-4">
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-mist-100">{task.title}</p>
                              {task.result && (
                                <p className="mt-1 text-sm text-mist-400">{task.result}</p>
                              )}
                            </div>
                            <StatusBadge status={task.status} />
                          </li>
                        ))}
                      </ul>
                    )}

                    {dept.review_note && (
                      <p className="mt-4 border-t border-ink-700 pt-3 text-sm text-mist-400">
                        <span className="font-mono text-[11px] uppercase tracking-wider text-mist-400">
                          Reviewer:{" "}
                        </span>
                        {dept.review_note}
                      </p>
                    )}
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
