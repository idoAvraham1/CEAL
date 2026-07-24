"use client";

import { useState } from "react";
import { useAuth } from "@/lib/auth";
import { gradeBand } from "@/lib/theme";
import { requestCoaching } from "@/lib/api";
import { isRefusal, type CoachResult } from "@/lib/types";
import { SessionCard } from "@/components/SessionCard";
import { Mascot } from "@/components/Mascot";
import { RequireAuth } from "@/components/RequireAuth";

export default function ChatPage() {
  return (
    <RequireAuth>
      <ChatPanel />
    </RequireAuth>
  );
}

function ChatPanel() {
  const { profile, signOut } = useAuth();

  const [problem, setProblem] = useState("");
  const [attempt, setAttempt] = useState("");
  const [result, setResult] = useState<CoachResult | null>(null);
  const [lastProblem, setLastProblem] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const band = gradeBand(profile?.grade);
  const name = profile?.display_name;

  async function send() {
    const text = problem.trim();
    if (!text || busy) return;
    setBusy(true);
    setError(null);
    setResult(null);
    setLastProblem(text);
    try {
      const r = await requestCoaching({
        text,
        attempt: attempt.trim() || null,
        grade: profile?.grade ?? null,
      });
      setResult(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSignOut() {
    await signOut();
    window.location.assign("/");
  }

  return (
    <div data-band={band} className="paper-grid flex min-h-full flex-1 flex-col">
      <header className="mx-auto flex w-full max-w-3xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2">
          <Mascot size={34} />
          <span className="font-serif text-xl font-semibold">CEAL</span>
        </div>
        <div className="flex items-center gap-4">
          {name && (
            <span className="text-sm text-[var(--color-muted)]">
              Hi, {name}
            </span>
          )}
          <button
            className="text-sm font-semibold text-[var(--accent)]"
            onClick={handleSignOut}
          >
            Sign out
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-6 pb-24">
        <div className="rounded-2xl border border-[var(--color-line)] bg-[var(--color-card)] p-5 shadow-sm">
          <h1 className="font-serif text-2xl font-semibold">
            What are we working on?
          </h1>
          <p className="mb-4 mt-1 text-sm text-[var(--color-muted)]">
            Type a math problem and I&apos;ll coach you with hints — never the
            answer.
          </p>

          <textarea
            className="field min-h-24 resize-y"
            placeholder="e.g. What is 20% of 80?"
            value={problem}
            onChange={(e) => setProblem(e.target.value)}
          />
          <input
            className="field mt-3"
            placeholder="Optional: what did you try? (helps me spot the mix-up)"
            value={attempt}
            onChange={(e) => setAttempt(e.target.value)}
          />
          <div className="mt-3 flex justify-end">
            <button className="btn-accent" onClick={send} disabled={busy}>
              {busy ? "Coaching…" : "Coach me"}
            </button>
          </div>
        </div>

        <div className="mt-6">
          {busy && (
            <div className="ceal-card p-6 text-center text-sm text-[var(--color-muted)]">
              Working through {lastProblem ? `“${lastProblem}”` : "your problem"}…
            </div>
          )}

          {error && !busy && (
            <div className="ceal-card p-5">
              <b style={{ color: "var(--color-warn)" }}>Couldn&apos;t coach that.</b>
              <p className="mt-1 text-sm text-[var(--color-muted)]">{error}</p>
            </div>
          )}

          {result && !busy && isRefusal(result) && (
            <div className="ceal-card p-5">
              <b style={{ color: "var(--color-warn)" }}>
                {result.reason_code || "Not allowed"}
              </b>
              <p className="mt-1 text-sm">{result.refusal}</p>
            </div>
          )}

          {result && !busy && !isRefusal(result) && (
            <SessionCard session={result} />
          )}
        </div>
      </main>
    </div>
  );
}
