import Link from "next/link";
import { OrgChain } from "@/components/layout/OrgChain";

export default function LandingPage() {
  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-6">
      <div className="grid-backdrop absolute inset-0 h-full w-full" />

      <div className="relative z-10 flex max-w-2xl flex-col items-center text-center">
        <span className="mb-6 rounded-full border border-ink-600 px-3 py-1 font-mono text-xs uppercase tracking-widest text-mist-300">
          Work in Progress
        </span>

        <h1 className="font-display text-4xl font-medium leading-tight tracking-tight text-mist-100 sm:text-5xl">
          Give it a mission.
          <br />
          <span className="text-signal-glow">It builds the organization.</span>
        </h1>

        <p className="mt-6 max-w-md text-base leading-relaxed text-mist-300">
          Prometheus breaks down a mission and runs it across a team of
          specialized agents. Early prototype, still incomplete.
        </p>

        <div className="mt-10">
          <OrgChain />
        </div>

        <div className="mt-10 flex gap-3">
          <Link
            href="/login"
            className="rounded-md bg-signal px-6 py-3 text-sm font-medium text-ink-950 transition-colors hover:bg-signal-glow"
          >
            Enter the console
          </Link>
        </div>
      </div>
    </main>
  );
}
