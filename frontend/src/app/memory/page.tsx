"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { clearTokens, isAuthenticated } from "@/lib/auth";
import type { MemoryEntry, MemoryEntryWithScore, User } from "@/types";

export default function MemoryPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [entries, setEntries] = useState<MemoryEntry[]>([]);
  const [searchResults, setSearchResults] = useState<MemoryEntryWithScore[] | null>(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    Promise.all([api.me(), api.listMemory()])
      .then(([userData, memoryData]) => {
        setUser(userData);
        setEntries(memoryData);
      })
      .catch(() => {
        clearTokens();
        router.replace("/login");
      })
      .finally(() => setLoading(false));
  }, [router]);

  async function handleSearch(e: FormEvent) {
    e.preventDefault();
    if (!query.trim()) {
      setSearchResults(null);
      return;
    }
    setSearching(true);
    try {
      const results = await api.searchMemory(query);
      setSearchResults(results);
    } finally {
      setSearching(false);
    }
  }

  const displayed: (MemoryEntry | MemoryEntryWithScore)[] = searchResults ?? entries;

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <span className="font-mono text-sm text-mist-400">Loading memory…</span>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1">
        <Header user={user} onLogout={() => { clearTokens(); router.push("/login"); }} />
        <main className="px-8 py-8">
          <div className="mb-6">
            <h1 className="font-display text-2xl font-medium text-mist-100">Organizational Memory</h1>
            <p className="mt-1 text-sm text-mist-400">
              Lessons the organization has learned from past missions. The Organization
              Builder consults this automatically when planning new missions.
            </p>
          </div>

          <form onSubmit={handleSearch} className="mb-6 flex gap-3">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search past lessons, e.g. &quot;referral program&quot;"
              className="flex-1 rounded-md border border-ink-600 bg-ink-900 px-3.5 py-2.5 text-sm text-mist-100
                placeholder:text-mist-400/60 transition-colors focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/50"
            />
            <Button type="submit" loading={searching}>Search</Button>
            {searchResults && (
              <Button
                type="button"
                variant="ghost"
                onClick={() => { setSearchResults(null); setQuery(""); }}
              >
                Clear
              </Button>
            )}
          </form>

          {displayed.length === 0 ? (
            <Card className="text-center">
              <p className="text-sm text-mist-300">
                {searchResults ? "No matching lessons found." : "No lessons recorded yet — complete a mission to populate memory."}
              </p>
            </Card>
          ) : (
            <div className="flex flex-col gap-3">
              {displayed.map((entry) => (
                <Card key={entry.id}>
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0">
                      <p className="font-display text-sm font-medium text-mist-100">{entry.title}</p>
                      <p className="mt-1 text-sm text-mist-300">{entry.content}</p>
                    </div>
                    {"relevance" in entry && (
                      <span className="shrink-0 rounded-full border border-signal/40 px-2.5 py-1 font-mono text-[11px] text-signal-glow">
                        {(entry.relevance * 100).toFixed(0)}% match
                      </span>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
