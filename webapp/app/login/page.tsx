"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Mascot } from "@/components/Mascot";

function LoginForm() {
  const { signIn, configured } = useAuth();
  const params = useSearchParams();
  const next = params.get("next") || "/chat";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const { error } = await signIn(email, password);
    if (error) {
      setBusy(false);
      setError(error);
      return;
    }
    // Full page load so the browser session is definitely available on /chat.
    window.location.assign(next.startsWith("/") ? next : "/chat");
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      {!configured && <ConfigWarning />}
      <label className="text-sm font-semibold">Email</label>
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
        required
      />
      {error && (
        <p className="text-sm font-semibold text-[var(--color-warn)]">{error}</p>
      )}
      <button className="btn-accent mt-2" disabled={busy}>
        {busy ? "Signing in…" : "Sign in"}
      </button>
      <p className="mt-2 text-center text-sm text-[var(--color-muted)]">
        New here?{" "}
        <Link href="/signup" className="font-semibold text-[var(--accent)]">
          Create an account
        </Link>
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <AuthShell title="Welcome back" subtitle="Sign in to keep learning.">
      <Suspense fallback={<div className="text-sm text-[var(--color-muted)]">Loading…</div>}>
        <LoginForm />
      </Suspense>
    </AuthShell>
  );
}

export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-1 items-center justify-center px-6 py-12">
      <div className="w-full max-w-sm">
        <Link href="/" className="mb-6 flex items-center justify-center gap-2">
          <Mascot size={40} />
          <span className="font-serif text-2xl font-semibold">CEAL</span>
        </Link>
        <div className="rounded-2xl border border-[var(--color-line)] bg-[var(--color-card)] p-6 shadow-sm">
          <h1 className="font-serif text-2xl font-semibold">{title}</h1>
          <p className="mb-5 mt-1 text-sm text-[var(--color-muted)]">
            {subtitle}
          </p>
          {children}
        </div>
      </div>
    </div>
  );
}

export function ConfigWarning() {
  return (
    <div className="rounded-xl border border-[#fde68a] bg-[var(--color-warn-soft)] p-3 text-xs text-[var(--color-warn)]">
      Supabase isn&apos;t configured yet. Add your keys to{" "}
      <code>.env.local</code> to enable real accounts.
    </div>
  );
}
