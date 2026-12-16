"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import Link from "next/link";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { User } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => {
        clearTokens();
        router.replace("/login");
      })
      .finally(() => setLoading(false));
  }, [router]);

  function handleLogout() {
    clearTokens();
    router.push("/login");
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <span className="font-mono text-sm text-mist-400">Loading console…</span>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={handleLogout} />
        <main className="relative px-8 py-8">
          <div className="grid-backdrop pointer-events-none absolute inset-0 h-full w-full" />
          <div className="relative z-10">
            <div className="mb-8 flex items-start justify-between gap-4">
              <div>
                <h1 className="font-display text-2xl font-medium text-mist-100">
                  Welcome back, {user?.full_name.split(" ")[0]}.
                </h1>
                <p className="mt-1 text-sm text-mist-400">
                  The Mission Engine is live. Give Prometheus an objective and it builds
                  the organization to complete it.
                </p>
              </div>
              <Link href="/missions/new">
                <Button>New Mission</Button>
              </Link>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <StatCard label="Account role" value={user?.role ?? "—"} />
              <StatCard label="Account status" value={user?.is_active ? "Active" : "Inactive"} />
              <StatCard label="Status" value="Incomplete" />
            </div>

            <Card className="mt-6">
              <h2 className="font-display text-base font-medium text-mist-100">What&apos;s next</h2>
              <ul className="mt-4 flex flex-col gap-3 text-sm text-mist-300">
                <RoadmapItem label="Optimization" note="Performance profiling and query tuning under real load" />
                <RoadmapItem label="CI/CD" note="Automated test + build pipeline on every commit" />
                <RoadmapItem label="Security hardening" note="Rate limiting, audit logging, secrets management" />
                <RoadmapItem label="Production deployment" note="Kubernetes-ready manifests and observability" />
              </ul>
            </Card>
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
      <p className="mt-2 font-display text-xl font-medium capitalize text-mist-100">{value}</p>
    </Card>
  );
}

function RoadmapItem({ label, note }: { label: string; note: string }) {
  return (
    <li className="flex items-start gap-3 border-t border-ink-700 pt-3 first:border-t-0 first:pt-0">
      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-ink-500" />
      <div>
        <p className="font-medium text-mist-100">{label}</p>
        <p className="text-mist-400">{note}</p>
      </div>
    </li>
  );
}
