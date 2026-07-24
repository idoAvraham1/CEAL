"use client";

import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { isValidPin } from "@/lib/pin";
import { AuthShell, ConfigWarning } from "@/app/login/page";

export default function SignupPage() {
  const { signUp, configured } = useAuth();

  const [displayName, setDisplayName] = useState("");
  const [grade, setGrade] = useState(7);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pin, setPin] = useState("");
  const [pin2, setPin2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!isValidPin(pin)) {
      setError("The parent code must be exactly 4 digits.");
      return;
    }
    if (pin !== pin2) {
      setError("The two parent codes don't match.");
      return;
    }

    setBusy(true);
    const { error } = await signUp({
      email,
      password,
      displayName,
      grade,
      pin,
    });
    if (error) {
      setBusy(false);
      setError(error);
      return;
    }
    // Full page load so the browser session is available on /chat.
    window.location.assign("/chat");
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="For the student. A grown-up sets a 4-digit code to reveal answers."
    >
      <form onSubmit={submit} className="flex flex-col gap-3">
        {!configured && <ConfigWarning />}

        <label className="text-sm font-semibold">Student&apos;s name</label>
        <input
          className="field"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          required
        />

        <label className="mt-1 text-sm font-semibold">Grade</label>
        <select
          className="field"
          value={grade}
          onChange={(e) => setGrade(Number(e.target.value))}
        >
          {[5, 6, 7, 8, 9].map((g) => (
            <option key={g} value={g}>
              Grade {g}
            </option>
          ))}
        </select>

        <label className="mt-1 text-sm font-semibold">Parent email</label>
        <input
          type="email"
          className="field"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />

        <label className="mt-1 text-sm font-semibold">Password</label>
        <input
          type="password"
          className="field"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={6}
          required
        />

        <div className="mt-2 rounded-xl border border-[var(--color-line)] bg-[var(--color-lock-soft)] p-3">
          <div className="text-sm font-semibold text-[var(--color-lock)]">
            Grown-up code
          </div>
          <p className="mb-2 text-xs text-[var(--color-muted)]">
            A 4-digit PIN. Only this reveals the final answer and worked
            solution.
          </p>
          <div className="flex gap-2">
            <input
              className="field text-center tracking-[0.3em]"
              inputMode="numeric"
              maxLength={4}
              placeholder="PIN"
              value={pin}
              onChange={(e) =>
                setPin(e.target.value.replace(/\D/g, "").slice(0, 4))
              }
              required
            />
            <input
              className="field text-center tracking-[0.3em]"
              inputMode="numeric"
              maxLength={4}
              placeholder="Confirm"
              value={pin2}
              onChange={(e) =>
                setPin2(e.target.value.replace(/\D/g, "").slice(0, 4))
              }
              required
            />
          </div>
        </div>

        {error && (
          <p className="text-sm font-semibold text-[var(--color-warn)]">
            {error}
          </p>
        )}

        <button className="btn-accent mt-2" disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </button>

        <p className="mt-2 text-center text-sm text-[var(--color-muted)]">
          Already have an account?{" "}
          <Link href="/login" className="font-semibold text-[var(--accent)]">
            Sign in
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}
