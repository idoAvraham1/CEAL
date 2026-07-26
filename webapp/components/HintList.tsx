"use client";

import { useState } from "react";
import type { Hint } from "@/lib/types";
import { IconHint, IconLock } from "@/components/Icons";
import { MathText } from "@/components/MathText";

export function HintList({
  hints,
  onStuck,
  stuckEnabled = true,
  stuckBusy = false,
}: {
  hints: Hint[];
  /** After all hints are shown — main exercise only. */
  onStuck?: (feedback: string, hintsSeen: number) => void;
  stuckEnabled?: boolean;
  stuckBusy?: boolean;
}) {
  const ordered = [...hints].sort((a, b) => a.level - b.level);
  const [shown, setShown] = useState(1);
  const [stuckOpen, setStuckOpen] = useState(false);
  const [feedback, setFeedback] = useState("");
  const total = ordered.length;
  const allShown = shown >= total && total > 0;

  function submitStuck() {
    const text = feedback.trim();
    if (!text || !onStuck || stuckBusy) return;
    onStuck(text, shown);
    setFeedback("");
    setStuckOpen(false);
  }

  return (
    <div>
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="font-mono-num text-xs text-[var(--color-muted)]">
          {shown} of {total} unlocked
        </div>
        <div className="progress-track w-28">
          <div
            className="progress-fill"
            style={{ width: `${(shown / Math.max(total, 1)) * 100}%` }}
          />
        </div>
      </div>

      {ordered.map((h, i) => {
        if (i < shown) {
          return (
            <div key={h.level} className="ceal-hint">
              <div className="lvl">
                <IconHint size={14} />
                Hint {h.level}
                {h.targets_mistake && (
                  <span
                    className="ml-1 font-semibold normal-case tracking-normal"
                    style={{ color: "var(--color-warn)" }}
                  >
                    · aimed at your attempt
                  </span>
                )}
              </div>
              <div className="mt-2 text-[15px] leading-relaxed">
                <MathText text={h.text} />
              </div>
            </div>
          );
        }

        return (
          <div key={h.level} className="ceal-hint-locked">
            <div className="lock-meta">
              <div className="lock-icon">
                <IconLock size={16} />
              </div>
              <div>
                <div className="lock-label">
                  Hint {h.level} of {total}
                </div>
                <div className="lock-sub">
                  Unlocks after you try Hint {shown}
                  {shown === 1 ? ". No skipping ahead." : ""}
                </div>
              </div>
            </div>
          </div>
        );
      })}

      {shown < total && (
        <div className="mt-3">
          <button
            type="button"
            className="btn btn-primary btn-md"
            onClick={() => setShown((s) => s + 1)}
          >
            <IconHint size={16} />
            Show next hint
          </button>
          <p className="mt-2 text-xs text-[var(--color-muted)]">
            Can&apos;t escape actual learning. Try the method before the next nudge.
          </p>
        </div>
      )}

      {allShown && onStuck && stuckEnabled && (
        <div className="mt-4 border-t border-[var(--color-line)] pt-3">
          {!stuckOpen ? (
            <button
              type="button"
              className="btn btn-secondary btn-md"
              onClick={() => setStuckOpen(true)}
              disabled={stuckBusy}
            >
              Still stuck? Tell Rad what doesn&apos;t click
            </button>
          ) : (
            <div className="space-y-2">
              <label className="block text-xs font-semibold text-[var(--color-muted)]">
                What still doesn&apos;t click?
              </label>
              <textarea
                className="field min-h-[72px] resize-none"
                placeholder="e.g. I don't get how to set up the equation"
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                disabled={stuckBusy}
              />
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="btn btn-primary btn-md"
                  onClick={submitStuck}
                  disabled={stuckBusy || !feedback.trim()}
                >
                  {stuckBusy ? "Coaching…" : "Get better hints"}
                </button>
                <button
                  type="button"
                  className="btn btn-quiet btn-md"
                  onClick={() => {
                    setStuckOpen(false);
                    setFeedback("");
                  }}
                  disabled={stuckBusy}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {allShown && onStuck && !stuckEnabled && (
        <p className="mt-3 text-xs text-[var(--color-muted)]">
          You&apos;ve used the stuck redo for this problem. Try a practice twin or ask in chat.
        </p>
      )}
    </div>
  );
}
