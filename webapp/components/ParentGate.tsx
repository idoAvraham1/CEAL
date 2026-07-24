"use client";

import { useState } from "react";
import type { SessionResponse } from "@/lib/types";
import { useAuth } from "@/lib/auth";
import { isValidPin } from "@/lib/pin";

export function ParentGate({ session }: { session: SessionResponse }) {
  const { verifyParentPin, profile } = useAuth();
  const [open, setOpen] = useState(false);
  const [entering, setEntering] = useState(false);
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const demoMode = !profile; // e.g. mock mode / not signed in

  async function submit() {
    setError(null);
    if (!isValidPin(pin)) {
      setError("Enter the 4-digit code.");
      return;
    }
    const ok = demoMode ? true : await verifyParentPin(pin);
    if (ok) {
      setOpen(true);
      setEntering(false);
      setPin("");
    } else {
      setError("That code isn't right.");
    }
  }

  return (
    <div className="ceal-parent">
      {!open ? (
        <div className="flex items-center justify-between gap-3 p-[16px_18px] px-[18px] py-4">
          <div>
            <b className="text-[var(--color-lock)]">Parents only</b>
            <div className="text-xs text-[var(--color-muted)]">
              Final answer + full worked solution
            </div>
          </div>
          {!entering ? (
            <button
              className="rounded-[10px] px-3.5 py-2.5 font-semibold text-white"
              style={{ background: "var(--color-lock)" }}
              onClick={() => setEntering(true)}
            >
              Unlock
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <input
                className="field w-24 text-center tracking-[0.3em]"
                inputMode="numeric"
                maxLength={4}
                placeholder="••••"
                autoFocus
                value={pin}
                onChange={(e) =>
                  setPin(e.target.value.replace(/\D/g, "").slice(0, 4))
                }
                onKeyDown={(e) => e.key === "Enter" && submit()}
              />
              <button
                className="rounded-[10px] px-3.5 py-2.5 font-semibold text-white"
                style={{ background: "var(--color-lock)" }}
                onClick={submit}
              >
                Go
              </button>
            </div>
          )}
        </div>
      ) : null}

      {error && (
        <div className="px-[18px] pb-2 text-sm font-semibold text-[var(--color-warn)]">
          {error}
        </div>
      )}
      {entering && demoMode && !open && (
        <div className="px-[18px] pb-3 text-xs text-[var(--color-muted)]">
          Demo mode: any 4-digit code works (real PIN check needs sign-in).
        </div>
      )}

      {open && (
        <div className="px-[18px] pb-[18px]">
          <div
            className="my-1 text-[22px] font-extrabold"
            style={{ color: "var(--color-lock)" }}
          >
            Answer: {session.parent_answer}
          </div>

          <h3 className="mt-3 mb-1.5 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
            Worked solution
          </h3>
          <ol className="ceal-steps">
            {session.solution_steps.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ol>

          {session.concept_summary && (
            <>
              <h3 className="mt-3 mb-1.5 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                Why this matters
              </h3>
              <p className="text-sm text-[#334155]">{session.concept_summary}</p>
            </>
          )}

          {session.teaching_notes && (
            <>
              <h3 className="mt-3 mb-1.5 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                Teaching note
              </h3>
              <p className="text-sm text-[#334155]">{session.teaching_notes}</p>
            </>
          )}

          {session.misconceptions_used?.length > 0 && (
            <>
              <h3 className="mt-3 mb-1.5 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                Misconceptions targeted
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {session.misconceptions_used.map((m, i) => (
                  <span
                    key={i}
                    className="rounded-full bg-[#f1f5f9] px-2 py-0.5 text-[11px] text-[#475569]"
                  >
                    {m}
                  </span>
                ))}
              </div>
            </>
          )}

          <button
            className="mt-4 text-xs font-semibold text-[var(--color-muted)] underline"
            onClick={() => setOpen(false)}
          >
            Hide again
          </button>
        </div>
      )}
    </div>
  );
}
