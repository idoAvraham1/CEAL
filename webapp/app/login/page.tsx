"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { AuthLayout, ConfigWarning } from "@/components/AuthLayout";
import { LoginHeaderActions } from "@/components/AppShell";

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
      <button className="btn btn-primary btn-md mt-2 w-full" disabled={busy}>
        {busy ? "Signing in…" : "Sign in"}
      </button>
      <p className="mt-3 text-center text-sm text-[var(--color-muted)]">
        New here?{" "}
        <Link href="/signup" className="link-text">
          Create an account
        </Link>
      </p>
      <p className="text-center text-sm text-[var(--color-muted)]">
        Parent?{" "}
        <Link href="/for-parents" className="link-text">
          See how CEAL works
        </Link>
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Pick up where you left off. Hints when you're stuck, full answers behind the parent PIN."
      headerRight={<LoginHeaderActions />}
    >
      <Suspense
        fallback={
          <div className="text-sm text-[var(--color-muted)]">Loading…</div>
        }
      >
        <LoginForm />
      </Suspense>
    </AuthLayout>
  );
}
