"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { Mission, User } from "@/types";

export default function MissionsPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [missions, setMissions] = useState<Mission[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    Promise.all([api.me(), api.listMissions()])
      .then(([userData, missionData]) => {
        setUser(userData);
        setMissions(missionData);
      })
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
        <span className="font-mono text-sm text-mist-400">Loading missions…</span>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={handleLogout} />
        <main className="px-8 py-8">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h1 className="font-display text-2xl font-medium text-mist-100">Missions</h1>
              <p className="mt-1 text-sm text-mist-400">
                Give Prometheus an objective. It builds the organization to complete it.
              </p>
            </div>
            <Link href="/missions/new">
              <Button>New Mission</Button>
            </Link>
          </div>

          {missions.length === 0 ? (
            <Card className="text-center">
              <p className="text-sm text-mist-300">No missions yet.</p>
              <Link href="/missions/new" className="mt-3 inline-block text-sm text-signal-glow hover:underline">
                Launch your first mission →
              </Link>
            </Card>
          ) : (
            <div className="flex flex-col gap-3">
              {missions.map((mission) => (
                <Link key={mission.id} href={`/missions/${mission.id}`}>
                  <Card className="transition-colors hover:border-signal/50">
                    <div className="flex items-start justify-between gap-4">
                      <div className="min-w-0">
                        <p className="truncate font-display text-base font-medium text-mist-100">
                          {mission.title || mission.objective}
                        </p>
                        <p className="mt-1 truncate text-sm text-mist-400">{mission.objective}</p>
                      </div>
                      <StatusBadge status={mission.status} />
                    </div>
                  </Card>
                </Link>
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
