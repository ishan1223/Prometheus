"use client";

import { OrgChain } from "@/components/layout/OrgChain";
import type { User } from "@/types";

export function Header({ user, onLogout }: { user: User | null; onLogout: () => void }) {
  return (
    <header className="flex flex-col gap-4 border-b border-ink-700 px-8 py-5 md:flex-row md:items-center md:justify-between">
      <OrgChain />
      {user && (
        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-sm font-medium text-mist-100">{user.full_name}</p>
            <p className="font-mono text-xs uppercase tracking-wider text-mist-400">{user.role}</p>
          </div>
          <button
            onClick={onLogout}
            className="rounded-md border border-ink-600 px-3 py-1.5 text-xs font-medium text-mist-300 transition-colors hover:border-danger hover:text-danger"
          >
            Sign out
          </button>
        </div>
      )}
    </header>
  );
}
