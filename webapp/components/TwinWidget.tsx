"use client";

import { useState } from "react";
import type { PracticeTwin } from "@/lib/types";
import { IconCheck, IconTwin } from "@/components/Icons";
import { MathText } from "@/components/MathText";
import { Mascot } from "@/components/Mascot";
import { SolutionUnlock } from "@/components/SolutionUnlock";

type Feedback = { kind: "correct" | "wrong" | "empty"; text: string } | null;

export function TwinWidget({
  twin,
  onResult,
}: {
  twin: PracticeTwin;
  onResult?: (correct: boolean) => void;
}) {
  const [value, setValue] = useState("");
  const [feedback, setFeedback] = useState<Feedback>(null);

  function check() {
    const got = value.trim().toLowerCase();
    const want = String(twin.parent_answer).trim().toLowerCase();
    if (!got) {
      setFeedback({ kind: "empty", text: "Type an answer first." });
      return;
    }
    const numMatch =
      !Number.isNaN(parseFloat(got)) &&
      parseFloat(got) === parseFloat(want);
    const ok = got === want || numMatch;
    if (ok) {
      setFeedback({ kind: "correct", text: "Nailed it. The method stuck." });
      onResult?.(true);
    } else {
      setFeedback({
        kind: "wrong",
        text: "Not quite. Check the hints and try the same moves.",
      });
      onResult?.(false);
    }
  }

  const stateClass =
    feedback?.kind === "correct"
      ? "is-correct"
      : feedback?.kind === "wrong"
        ? "is-wrong"
        : "";

  const steps = twin.solution_steps ?? [];

  return (
    <div className={`ceal-twin ${stateClass}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex gap-2 text-[15px] leading-relaxed">
          <IconTwin size={18} className="mt-0.5 shrink-0 text-[var(--accent)]" />
          <MathText text={twin.problem_text} />
        </div>
        {twin.difficulty && (
          <span className="shrink-0 rounded-md bg-[var(--color-paper-deep)] px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide text-[var(--color-muted)]">
            {twin.difficulty.replace(/_/g, " ")}
          </span>
        )}
      </div>
      <div className="mt-3 flex gap-2">
        <input
          className="field flex-1 font-mono-num"
          placeholder="Your answer"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && check()}
          disabled={feedback?.kind === "correct"}
        />
        <button
          type="button"
          className="btn btn-secondary btn-md"
          onClick={check}
          disabled={feedback?.kind === "correct"}
        >
          Check
        </button>
      </div>
      {feedback && (
        <div
          className="mt-2 flex items-center gap-1.5 text-sm font-semibold"
          style={{
            color:
              feedback.kind === "correct"
                ? "var(--color-good)"
                : "var(--color-warn)",
          }}
        >
          {feedback.kind === "wrong" && (
            <Mascot size={28} pose="stuck" className="shrink-0" />
          )}
          {feedback.kind === "correct" && <IconCheck size={14} />}
          {feedback.text}
        </div>
      )}

      {steps.length > 0 || twin.parent_answer ? (
        <SolutionUnlock
          compact
          title="Twin solution"
          subtitle="PIN unlocks the worked solution for this practice problem."
          answer={twin.parent_answer}
          solutionSteps={steps}
        />
      ) : null}
    </div>
  );
}
