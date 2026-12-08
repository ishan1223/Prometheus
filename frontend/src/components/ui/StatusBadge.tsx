const STATUS_STYLES: Record<string, string> = {
  pending: "border-mist-400/40 text-mist-300",
  idle: "border-mist-400/40 text-mist-300",
  planning: "border-signal/50 text-signal-glow",
  organizing: "border-signal/50 text-signal-glow",
  executing: "border-signal/50 text-signal-glow",
  working: "border-signal/50 text-signal-glow",
  in_progress: "border-signal/50 text-signal-glow",
  active: "border-signal/50 text-signal-glow",
  reviewing: "border-ember/50 text-ember",
  blocked: "border-ember/50 text-ember",
  completed: "border-success/50 text-success",
  done: "border-success/50 text-success",
  failed: "border-danger/50 text-danger",
};

export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] ?? "border-mist-400/40 text-mist-300";
  const isLive = ["planning", "organizing", "executing", "working", "in_progress", "active"].includes(status);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[11px] uppercase tracking-wider ${style}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full bg-current ${isLive ? "animate-pulse" : ""}`} />
      {status.replace("_", " ")}
    </span>
  );
}
