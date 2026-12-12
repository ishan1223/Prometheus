"use client";

import type { AgentSummary, DepartmentSummary } from "@/types";

const ROLE_STYLES: Record<string, string> = {
  board: "border-signal/50 bg-signal/10 text-signal-glow",
  manager: "border-ember/50 bg-ember/10 text-ember",
  worker: "border-ink-600 bg-ink-800 text-mist-200",
  reviewer: "border-success/40 bg-success/10 text-success",
};

function AgentChip({ agent }: { agent: AgentSummary }) {
  const style = ROLE_STYLES[agent.role] ?? ROLE_STYLES.worker;
  return (
    <div className={`rounded-md border px-2.5 py-1.5 text-center font-mono text-[11px] leading-tight ${style}`}>
      {agent.title}
    </div>
  );
}

/**
 * Visual org chart: Board row at top, connected down to a row of
 * department nodes, each expanding into its manager/workers/reviewer.
 * Pure CSS (border-based connector lines) — no charting library needed
 * for a tree this shallow.
 */
export function OrgChart({
  boardAgents,
  departments,
  agents,
}: {
  boardAgents: AgentSummary[];
  departments: DepartmentSummary[];
  agents: AgentSummary[];
}) {
  if (departments.length === 0) return null;

  return (
    <div className="overflow-x-auto py-2">
      <div className="flex min-w-max flex-col items-center">
        {boardAgents.length > 0 && (
          <>
            <div className="flex flex-wrap justify-center gap-2">
              {boardAgents.map((agent) => (
                <AgentChip key={agent.id} agent={agent} />
              ))}
            </div>
            <div className="h-6 w-px bg-ink-600" />
          </>
        )}

        <div className="flex gap-8">
          {departments.map((dept, i) => {
            const deptAgents = agents.filter((a) => a.department_id === dept.id);
            const manager = deptAgents.find((a) => a.role === "manager");
            const workers = deptAgents.filter((a) => a.role === "worker");
            const reviewer = deptAgents.find((a) => a.role === "reviewer");

            return (
              <div key={dept.id} className="relative flex flex-col items-center">
                {departments.length > 1 && (
                  <div
                    className={`absolute -top-6 h-6 border-t border-ink-600 ${
                      i === 0
                        ? "left-1/2 right-0 border-l"
                        : i === departments.length - 1
                          ? "left-0 right-1/2 border-r"
                          : "left-0 right-0"
                    }`}
                  />
                )}
                <div className="h-6 w-px bg-ink-600" />

                <div className="rounded-lg border border-ink-600 bg-ink-800/60 px-4 py-3 text-center">
                  <p className="font-display text-xs font-medium text-mist-100">{dept.name}</p>
                </div>

                <div className="h-4 w-px bg-ink-600" />
                <div className="flex flex-col items-center gap-1.5">
                  {manager && <AgentChip agent={manager} />}
                  {workers.length > 0 && (
                    <div className="flex gap-1.5">
                      {workers.map((w) => (
                        <AgentChip key={w.id} agent={w} />
                      ))}
                    </div>
                  )}
                  {reviewer && <AgentChip agent={reviewer} />}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
