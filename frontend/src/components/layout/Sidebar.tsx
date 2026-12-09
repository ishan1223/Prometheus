"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { label: "Overview", href: "/dashboard" },
  { label: "Missions", href: "/missions" },
  { label: "Memory", href: "/memory" },
  { label: "Analytics", href: "/analytics" },
  { label: "Organization", href: null },
  { label: "Agents", href: null },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-60 shrink-0 flex-col border-r border-ink-700 px-4 py-6 md:flex">
      <div className="mb-8 flex items-center gap-2 px-2">
        <div className="h-6 w-6 rounded-sm bg-signal" style={{ clipPath: "polygon(50% 0%, 100% 100%, 0% 100%)" }} />
        <span className="font-display text-lg font-medium tracking-tight text-mist-100">Prometheus</span>
      </div>
      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const isActive = item.href && pathname?.startsWith(item.href);
          const content = (
            <div className="flex items-center justify-between">
              {item.label}
              {!item.href && (
                <span className="font-mono text-[10px] uppercase tracking-wider text-mist-400/50">
                  WIP
                </span>
              )}
            </div>
          );

          if (!item.href) {
            return (
              <div
                key={item.label}
                className="cursor-not-allowed rounded-md px-3 py-2 text-sm font-medium text-mist-400/50"
              >
                {content}
              </div>
            );
          }

          return (
            <Link
              key={item.label}
              href={item.href}
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-signal/10 text-signal-glow"
                  : "text-mist-300 hover:bg-ink-700 hover:text-mist-100"
              }`}
            >
              {content}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
