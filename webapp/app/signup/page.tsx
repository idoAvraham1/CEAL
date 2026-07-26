"use client";

import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { isValidPin } from "@/lib/pin";
import { AuthLayout, ConfigWarning } from "@/components/AuthLayout";
import { SignupHeaderActions } from "@/components/AppShell";
import { IconPin } from "@/components/Icons";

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
      setError("The parent PIN must be exactly 4 digits.");
      return;
    }
    if (pin !== pin2) {
      setError("The two PINs don't match.");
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
    window.location.assign("/chat");
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Student account first. Then set the parent PIN that unlocks full solutions. That is the trust piece."
      headerRight={<SignupHeaderActions />}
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

        {/* PIN: highest visual weight trust mechanic */}
        <div
          className="mt-3 rounded-[14px] border-2 p-4"
          style={{
            borderColor: "var(--color-lock)",
            background:
              "linear-gradient(165deg, var(--color-lock-soft) 0%, #fff 70%)",
          }}
        >
          <div className="flex items-start gap-3">
            <div
              className="grid h-11 w-11 shrink-0 place-items-center rounded-xl text-white"
              style={{ background: "var(--color-lock)" }}
            >
              <IconPin size={20} />
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-base font-bold text-[var(--color-lock)]">
                Parent PIN (required)
              </div>
              <p className="mt-1 text-sm leading-snug text-[var(--color-muted)]">
                This 4-digit PIN is the only way to reveal the final answer and
                worked solution. Students never see it.{" "}
                <Link
                  href="/for-parents"
                  className="link-text link-text--solution"
                >
                  Why we do this
                </Link>
              </p>
            </div>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-[var(--color-lock)]">
                PIN
              </label>
              <input
                className="field text-center text-lg font-mono-num tracking-[0.25em]"
                inputMode="numeric"
                maxLength={4}
                placeholder="••••"
                value={pin}
                onChange={(e) =>
                  setPin(e.target.value.replace(/\D/g, "").slice(0, 4))
                }
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-[var(--color-lock)]">
                Confirm
              </label>
              <input
                className="field text-center text-lg font-mono-num tracking-[0.25em]"
                inputMode="numeric"
                maxLength={4}
                placeholder="••••"
                value={pin2}
                onChange={(e) =>
                  setPin2(e.target.value.replace(/\D/g, "").slice(0, 4))
                }
                required
              />
            </div>
          </div>
        </div>

        {error && (
          <p className="text-sm font-semibold text-[var(--color-warn)]">
            {error}
          </p>
        )}

        <button className="btn btn-primary btn-md mt-2 w-full" disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </button>

        <p className="mt-2 text-center text-sm text-[var(--color-muted)]">
          Already have an account?{" "}
          <Link href="/login" className="link-text">
            Sign in
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
