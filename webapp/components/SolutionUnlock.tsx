"use client";

import { useState, type ReactNode } from "react";
import { useAuth } from "@/lib/auth";
import { isValidPin } from "@/lib/pin";
import { IconPin, IconUnlock } from "@/components/Icons";
import { MathText } from "@/components/MathText";
import { Mascot } from "@/components/Mascot";

/**
 * Per-problem PIN unlock: worked solution steps (parent view).
 * Reused for the main exercise and each practice twin.
 * Short ``parent_answer`` is not shown — steps are the source of truth.
 */
export function SolutionUnlock({
  title = "Full solution",
  subtitle = "Worked solution for parents. Locked so practice comes first.",
  answer,
  solutionSteps = [],
  compact = false,
  extras,
}: {
  title?: string;
  subtitle?: string;
  /** Optional; kept for API compat / rare fallback if steps are empty. */
  answer?: string;
  solutionSteps?: string[];
  /** Smaller chrome for nesting under a twin card. */
  compact?: boolean;
  /** Optional blocks shown only when unlocked (concept / teaching notes). */
  extras?: ReactNode;
}) {
  const { verifyParentPin, profile } = useAuth();
  const [open, setOpen] = useState(false);
  const [entering, setEntering] = useState(false);
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const demoMode = !profile;

  const steps = solutionSteps.filter((s) => String(s || "").trim());
  const fallbackAnswer = String(answer || "").trim();

  async function submit() {
    setError(null);
    if (!isValidPin(pin)) {
      setError("Enter the 4-digit PIN.");
      return;
    }
    const ok = demoMode ? true : await verifyParentPin(pin);
    if (ok) {
      setOpen(true);
      setEntering(false);
      setPin("");
    } else {
      setError("That PIN isn't right.");
    }
  }

  const shell = compact
    ? "mt-3 rounded-[var(--elev-2-radius)] border border-[var(--color-line)] bg-[var(--color-surface-sunken)]"
    : "ceal-parent";

  return (
    <div className={shell}>
      {!open ? (
        <div
          className={`flex items-center justify-between gap-3 ${
            compact ? "px-3 py-3" : "px-[18px] py-4"
          }`}
        >
          <div className="flex min-w-0 items-start gap-3">
            {!compact && (
              <Mascot size={44} pose="locked" className="shrink-0" />
            )}
            <div className="min-w-0">
              <b className="text-[var(--color-lock)]">{title}</b>
              <div className="text-xs text-[var(--color-muted)]">{subtitle}</div>
            </div>
          </div>
          {!entering ? (
            <button
              type="button"
              className="btn btn-solution btn-md shrink-0"
              onClick={() => setEntering(true)}
            >
              <IconUnlock size={14} />
              Unlock
            </button>
          ) : (
            <div className="flex shrink-0 items-center gap-2">
              <div className="relative">
                <IconPin
                  size={14}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted)]"
                />
                <input
                  className="field w-28 pl-8 text-center font-mono-num tracking-[0.25em]"
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="••••"
                  autoFocus
                  value={pin}
                  onChange={(e) =>
                    setPin(e.target.value.replace(/\D/g, "").slice(0, 4))
                  }
                  onKeyDown={(e) => e.key === "Enter" && void submit()}
                />
              </div>
              <button
                type="button"
                className="btn btn-solution btn-md"
                onClick={() => void submit()}
              >
                Go
              </button>
            </div>
          )}
        </div>
      ) : null}

      {error && (
        <div
          className={`text-sm font-semibold text-[var(--color-warn)] ${
            compact ? "px-3 pb-2" : "px-[18px] pb-2"
          }`}
        >
          {error}
        </div>
      )}
      {entering && demoMode && !open && (
        <div
          className={`text-xs text-[var(--color-muted)] ${
            compact ? "px-3 pb-3" : "px-[18px] pb-3"
          }`}
        >
          Demo mode: any 4-digit PIN works. Real PIN checks need sign-in.
        </div>
      )}

      {open && (
        <div
          className={`unlock-pop ${
            compact ? "px-3 pb-3 pt-2" : "px-[18px] pb-[18px] pt-2"
          }`}
        >
          <div className="mb-2 inline-flex items-center gap-1.5 rounded-md bg-white/70 px-2 py-1 text-[11px] font-bold uppercase tracking-wide text-[var(--color-lock)]">
            <IconUnlock size={12} />
            Unlocked
          </div>

          <div
            className={`font-bold ${compact ? "text-lg" : "text-[22px]"}`}
            style={{ color: "var(--color-lock)" }}
          >
            Solution steps
          </div>

          {steps.length > 0 ? (
            <ol className="ceal-steps mt-3">
              {steps.map((s, i) => (
                <li key={i}>
                  <MathText text={s} />
                </li>
              ))}
            </ol>
          ) : fallbackAnswer ? (
            <p
              className={`mt-3 font-mono-num ${compact ? "text-base" : "text-lg"}`}
              style={{ color: "var(--color-ink)" }}
            >
              <MathText text={fallbackAnswer} />
            </p>
          ) : (
            <p className="mt-3 text-sm text-[var(--color-muted)]">
              No worked solution was returned for this problem.
            </p>
          )}

          {extras}

          <button
            type="button"
            className="btn btn-quiet btn-sm mt-4"
            onClick={() => setOpen(false)}
          >
            Lock again
          </button>
        </div>
      )}
    </div>
  );
}
