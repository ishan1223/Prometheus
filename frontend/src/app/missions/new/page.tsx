"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { api, ApiError } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { User } from "@/types";

export default function NewMissionPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [objective, setObjective] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    api.me().catch(() => {
      clearTokens();
      router.replace("/login");
    }).then((u) => u && setUser(u));
  }, [router]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const mission = await api.createMission(objective);
      router.push(`/missions/${mission.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create mission. Try again.");
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="flex justify-center px-8 py-12">
          <Card className="w-full max-w-xl">
            <h1 className="font-display text-xl font-medium text-mist-100">New Mission</h1>
            <p className="mt-1 text-sm text-mist-400">
              Describe what you want accomplished. The Executive Board, Organization
              Builder, and worker agents take it from there.
            </p>

            <form onSubmit={handleSubmit} className="mt-6 flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="objective" className="text-xs font-medium uppercase tracking-wider text-mist-300">
                  Objective
                </label>
                <textarea
                  id="objective"
                  required
                  minLength={10}
                  maxLength={2000}
                  rows={5}
                  value={objective}
                  onChange={(e) => setObjective(e.target.value)}
                  placeholder="e.g. Launch a referral program that grows our user base by rewarding existing customers"
                  className="resize-none rounded-md border border-ink-600 bg-ink-900 px-3.5 py-2.5 text-sm text-mist-100
                    placeholder:text-mist-400/60 transition-colors focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/50"
                />
              </div>

              {error && (
                <p className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
                  {error}
                </p>
              )}

              <Button type="submit" loading={loading} className="w-full">
                Launch Mission
              </Button>
            </form>
          </Card>
        </main>
      </div>
    </div>
  );
}
