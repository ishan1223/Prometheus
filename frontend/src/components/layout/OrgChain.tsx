"use client";

/**
 * Visualizes the mission execution pipeline stages.
 */
const STAGES = [
  { label: "Mission", active: true },
  { label: "Board", active: true },
  { label: "Departments", active: true },
  { label: "Workers", active: true },
  { label: "Reviewers", active: true },
  { label: "Reflection", active: true },
];

export function OrgChain() {
  return (
    <div className="flex items-center gap-0 overflow-x-auto py-1">
      <ChainNode label="Foundation" active pulse />
      {STAGES.map((stage) => (
        <ChainNode key={stage.label} label={stage.label} active={stage.active} />
      ))}
    </div>
  );
}

function ChainNode({
  label,
  active,
  pulse,
}: {
  label: string;
  active: boolean;
  pulse?: boolean;
}) {
  return (
    <div className="flex items-center">
      <div
        className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-mono tracking-tight whitespace-nowrap
          ${active ? "border-signal/60 bg-signal/10 text-signal-glow" : "border-ink-600 text-mist-400"}`}
      >
        <span
          className={`h-1.5 w-1.5 rounded-full ${
            active ? "bg-signal" : "bg-mist-400/40"
          } ${pulse ? "animate-pulse" : ""}`}
        />
        {label}
      </div>
      <div className={`h-px w-6 ${active ? "bg-signal/40" : "bg-ink-600"}`} />
    </div>
  );
}
